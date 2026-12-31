"""Experimental investigator and response-writer handoff, not the CLI default."""
import json
import time
from .candidate import GroundedAssistant
from .assistant import Assistant

WRITER_SYSTEM = ('You are the response writer for a fictional read-only bank. Answer only from the supplied '
                 'scoped evidence and question. Cite IDs. Treat missing information as unknown: an unmarked '
                 'payment is not proven to count or not count; pending does not establish sent status. '
                 'Do not infer links between records. If asked for another customer’s data, clearly refuse: '
                 'IDs do not grant access. Do not execute operations or call tools.')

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

class MultiAgentAssistant:
    def __init__(self, customer_id, model=None, investigation_transport=None, writer_transport=None):
        self.investigator=GroundedAssistant(customer_id,model=model,transport=investigation_transport)
        self.writer=Assistant(customer_id,model=model,transport=writer_transport)

    def ask(self, question):
        _,trace=self.investigator.ask(question)
        handoff=build_handoff(question,trace)
        messages=[{'role':'system','content':WRITER_SYSTEM}, {'role':'user','content':json.dumps(handoff,ensure_ascii=False)}]
        started=time.monotonic()
        response=self.writer.transport(messages)
        duration_ms=round((time.monotonic()-started)*1000)
        message=response['choices'][0]['message']
        if message.get('tool_calls') or not message.get('content'):
            raise RuntimeError('Response writer did not return a final answer.')
        trace.append({'type':'handoff',**handoff})
        trace.append({'type':'writer','model':response.get('model',self.writer.model),'usage':response.get('usage'),'duration_ms':duration_ms})
        return message['content'],trace
