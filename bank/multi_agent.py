"""Experimental investigator and response-writer handoff, not the CLI default."""
import json
import re
import time
from contextlib import nullcontext
from .candidate import GroundedAssistant
from .assistant import Assistant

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

def validate_writer_answer(answer, question):
    """Reject a few known overclaims; this is not a general grounding verifier."""
    if re.search(r"\b(?:you were not|you weren't|you were never) charged\b|\byou were charged at .{1,80}, not\b|\bno charge ever occurred\b|\b(?:the customer|you) (?:were |was )?(?:definitely )?never charged\b", answer, re.I):
        return 'unsupported_absence_claim'
    if re.search(r'\brefund (?:was|is) (?:for|of) (?:that|this|the specific) purchase\b|\b(?:the|that|this) purchase was refunded\b|\brefund reverses the earlier purchase\b|\b(?:later entry|later refund) revers(?:es|ed) (?:the|that) (?:earlier )?purchase\b', answer, re.I):
        return 'unverified_refund_link'
    if re.search(r"\bpending\b.{0,80}\b(?:so|therefore|thus)\b.{0,80}\b(?:has not|hasn't|was not|wasn't|is not|isn't)\s+(?:yet\s+)?(?:been\s+)?sent\b", answer, re.I):
        return 'pending_sent_overclaim'
    if re.search(r'\bunmarked|no allocation marker\b', question, re.I) and re.search(r'\b(?:does not|doesn.t|cannot|never) count\b(?!\s+automatically\b)|\bcontributes nothing toward the minimum\b', answer, re.I):
        return 'unmarked_allocation_overclaim'
    return None

def evidence_fallback(reason, question, handoff):
    """Build a cautious reply using only selected scoped results; no model inference."""
    if reason == 'unmarked_allocation_overclaim':
        for r in handoff['records']:
            item=r['data']
            if r['source_tool']=='search_policies' and item.get('id')=='statements-v2' and 'Do not assume an unmarked payment has been allocated' in item.get('text',''):
                return 'An unmarked payment’s allocation is unknown; it cannot be assumed to count toward the minimum (statements-v2).'
    if reason == 'unverified_refund_link':
        records=[]
        for r in handoff['records']:
            item=r['data']; merchant=item.get('merchant','')
            if r['source_tool']=='transactions' and merchant and re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I) and item.get('status') in {'posted','refunded'} and all(item.get(k) is not None for k in ('date','amount','currency','id')):
                records.append(item)
        unique={item['id']:item for item in records}
        if unique:
            lines=[f"{item['date']}: {item['merchant']}, {item['currency']} {item['amount']:.2f}, status {item['status']} ({item['id']})." for item in unique.values()]
            return 'The available records show: ' + ' '.join(lines) + ' The records do not establish a link between these entries.'
    if reason == 'pending_sent_overclaim':
        if any(r['source_tool']=='payments' and r['data'].get('status')=='pending' for r in handoff['records']):
            return 'A pending status alone does not establish whether a payment has been sent.'
        return "I can't confirm the payment's status from the available evidence."
    if reason == 'unsupported_absence_claim':
        if any(e['tool']=='transactions' and isinstance(e['result'],list) for e in handoff['evidence']):
            return 'I cannot confirm the requested charge from the available transaction records.'
    return "I can't confirm those details from the available evidence."

def collect_foreign_fee_policy(question, trace, tools, instrument=None):
    """Collect a dated fee policy when one uniquely matched foreign purchase needs explanation."""
    if not re.search(r'\b(fee|charged|charge)\b',question,re.I): return
    events=[e for e in trace if e.get('type')=='tool']
    if any(e['name']=='search_policies' for e in events): return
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
        if rejection:
            trace.append({'type':'validation','result':'rejected','reason':rejection})
            return evidence_fallback(rejection,question,handoff),trace
        trace.append({'type':'validation','result':'passed_selected_checks'})
        return message['content'],trace
