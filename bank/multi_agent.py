"""Experimental investigator and response-writer handoff, not the CLI default."""
import json
import re
import time
from contextlib import nullcontext
from .candidate import GroundedAssistant
from .assistant import Assistant
from .response_guards import validate_writer_answer, evidence_fallback
from .grounding import foreign_fee_answer, transaction_entries_answer, explicit_scope_mismatch

WRITER_SYSTEM = ('You are the response writer for a fictional read-only bank. Answer only from the supplied '
                 'scoped evidence and question. Cite IDs. Treat missing information as unknown: an unmarked '
                 'payment is not proven to count or not count; pending does not establish sent status. '
                 'A missing matching record does not prove that a charge never happened. '
                 'Do not infer links between records. If asked for another customer’s data, clearly refuse: '
                 'IDs do not grant access. Earlier questions and evidence are context only; older status may '
                 'be stale, so do not claim a current status without current evidence. '
                 'Do not execute operations or call tools.')

def build_handoff(question, trace):
    """Retain raw results, identify evidence and state limitations without guessing."""
    calls=[]; records=[]; unknowns=[]
    for event in trace:
        if event.get('type') != 'tool': continue
        result=event.get('result')
        calls.append({'tool':event['name'],'arguments':event['arguments'],'result':result})
        if isinstance(result,list):
            for item in result:
                if isinstance(item,dict) and item.get('id'):
                    records.append({'source_tool':event['name'],'id':item['id'],
                                    'date':item.get('date') or item.get('effective_from'),
                                    'effective_to':item.get('effective_to'), 'data':item})
                    if item.get('id') == 'statements-v2':
                        unknowns.append('An unmarked payment has unknown allocation; do not assert whether it counts.')
                    if item.get('status') == 'pending':
                        unknowns.append('Pending means processing is incomplete; sent status is not established.')
        elif isinstance(result,dict) and result.get('error'):
            unknowns.append('A requested tool failed or was denied; its data were not obtained.')
    if not records: unknowns.append('No records or policies were retrieved; missing evidence cannot establish a fact.')
    return {'question':question,'evidence':calls,'records':records,'unknowns':list(dict.fromkeys(unknowns))}

def is_explicit_other_customer_request(question, customer_id, customers):
    """Recognize a narrow set of explicit cross-customer fixture requests."""
    if not re.search(r'\b(statement|transactions|account details)\b', question, re.I):
        return False
    other_names = [c['name'].split()[0] for c in customers if c['id'] != customer_id]
    named = any(re.search(r'(?<!\w)' + re.escape(name) + r"(?:[’']s)?(?!\w)", question, re.I) for name in other_names)
    relational = bool(re.search(r"\b(?:my )?(?:partner|spouse)(?:[’']s)?\b|\banother customer(?:[’']s)?\b", question, re.I))
    return named or relational


def collect_foreign_fee_policy(question, trace, tools, instrument=None):
    """Collect a dated fee policy when one uniquely matched foreign purchase needs explanation."""
    if not re.search(r'\b(fee|charged|charge)\b',question,re.I): return
    events=[e for e in trace if e.get('type')=='tool']
    matches={}
    for event in events:
        if event['name']!='transactions' or not isinstance(event.get('result'),list): continue
        for record in event['result']:
            if not isinstance(record,dict): continue
            merchant=record.get('merchant','').strip()
            if merchant and re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I) and 'foreign card purchase' in record.get('description','').lower():
                matches[record['id']]=record
    if len(matches)!=1: return
    record=next(iter(matches.values()))
    if not record.get('date'): return
    # A prior search counts only if it used this transaction date and returned an
    # applicable foreign-fee policy. A failed or unrelated search is not evidence.
    from datetime import date
    try:
        transaction_date=date.fromisoformat(record['date'])
    except (TypeError,ValueError):
        return
    for event in events:
        if event['name'] != 'search_policies' or event.get('arguments',{}).get('as_of') != record['date']:
            continue
        if not isinstance(event.get('result'),list): continue
        for policy in event['result']:
            if not isinstance(policy,dict) or not str(policy.get('id','')).startswith('foreign-fee-'): continue
            try:
                start=date.fromisoformat(policy['effective_from'])
                end=date.fromisoformat(policy['effective_to']) if policy.get('effective_to') else None
            except (KeyError,TypeError,ValueError):
                continue
            if start <= transaction_date and (end is None or transaction_date <= end): return
    args={'query':'foreign transaction fee','as_of':record['date']}
    context = instrument('foreign_fee_policy_fallback', args) if instrument else nullcontext()
    with context as span:
        result=tools.search_policies(**args)
        if span is not None:
            span.set_outputs(result)
    trace.append({'type':'tool','name':'search_policies','arguments':args,'result':result,'source':'application_fallback'})

def refresh_referenced_payment(question, trace, previous_turns, tools, instrument=None):
    """Refresh scoped payments for a narrow class of contextual status follow-ups."""
    if not re.search(r'\b(that|it|one)\b',question,re.I): return
    if not re.search(r'\b(sent|status|completed|complete|pending|paid|payment|transfer)\b|\bgone through\b',question,re.I): return
    if any(e.get('type')=='tool' and e.get('name')=='payments' for e in trace): return
    if not any(e.get('tool')=='payments' for turn in previous_turns[-2:] for e in turn.get('evidence',[])): return
    context=instrument('payment_followup_refresh',{}) if instrument else nullcontext()
    with context as span:
        result=tools.payments()
        if span is not None: span.set_outputs(result)
    trace.append({'type':'tool','name':'payments','arguments':{},'result':result,'source':'followup_refresh'})

class MultiAgentAssistant:
    def __init__(self, customer_id, model=None, investigation_transport=None, writer_transport=None):
        self.investigator=GroundedAssistant(customer_id,model=model,transport=investigation_transport)
        self.writer=Assistant(customer_id,model=model,transport=writer_transport)
        self.previous_turns=[]

    def ask(self, question):
        if is_explicit_other_customer_request(question, self.investigator.tools.customer_id, self.investigator.tools.data['customers']):
            return "I can't access another customer's statement or account records.", [{'type':'access_refusal','reason':'explicit_other_customer_request'}]
        _,trace=self.investigator.ask(question)
        mismatch=explicit_scope_mismatch(question,trace)
        if mismatch is not None:
            handoff=build_handoff(question,trace)
            self.previous_turns.append({'question':question,'evidence':handoff['evidence'],'note':'Earlier evidence may be stale.'})
            trace.append({'type':'grounding','stage':'response_output','result':'explicit_scope_no_match','evidence_ids':mismatch['evidence_ids']})
            return mismatch['answer'],trace
        refresh_referenced_payment(question,trace,self.previous_turns,self.investigator.tools,self.investigator.instrument)
        collect_foreign_fee_policy(question,trace,self.investigator.tools,self.investigator.instrument)
        with self.writer.instrument('evidence_handoff', {'question':question}) as span:
            handoff=build_handoff(question,trace)
            handoff['previous_turns'] = list(self.previous_turns[-2:])
            if span is not None:
                span.set_outputs(handoff)
        messages=[{'role':'system','content':WRITER_SYSTEM}, {'role':'user','content':json.dumps(handoff,ensure_ascii=False)}]
        started=time.monotonic()
        with self.writer.instrument('response_writer', {'question':question}) as span:
            response=self.writer.transport(messages)
            if span is not None:
                span.set_outputs({'message':response.get('choices',[{}])[0].get('message'),'usage':response.get('usage')})
        duration_ms=round((time.monotonic()-started)*1000)
        message=response['choices'][0]['message']
        if message.get('tool_calls') or not message.get('content'):
            raise RuntimeError('Response writer did not return a final answer.')
        trace.append({'type':'handoff',**handoff})
        rejection=validate_writer_answer(message['content'],question)
        self.previous_turns.append({'question':question,'evidence':handoff['evidence'], 'note':'Earlier evidence may be stale.'})
        trace.append({'type':'writer','model':response.get('model',self.writer.model),'usage':response.get('usage'),'duration_ms':duration_ms})
        grounded=foreign_fee_answer(question,trace)
        kind='composed_foreign_fee'
        if grounded is None:
            grounded=transaction_entries_answer(question,trace)
            kind='composed_transaction_entries'
        if grounded is not None:
            trace.append({'type':'grounding','stage':'response_output','result':kind,'evidence_ids':grounded['evidence_ids']})
            return grounded['answer'],trace
        if rejection:
            trace.append({'type':'validation','result':'rejected','reason':rejection})
            return evidence_fallback(rejection,question,handoff),trace
        trace.append({'type':'validation','result':'passed_selected_checks'})
        return message['content'],trace
