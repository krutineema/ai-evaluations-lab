import json
import unittest
from bank.multi_agent import MultiAgentAssistant

class MultiAgentTests(unittest.TestCase):
    def test_handoff_uses_only_scoped_evidence(self):
        calls=[]
        def investigator(messages):
            calls.append(1)
            if len(calls)==1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'x','type':'function','function':{'name':'payments','arguments':'{}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Unverified investigator text'}}]}
        def writer(messages):
            data=json.loads(messages[-1]['content'])
            self.assertNotIn('pay_004',json.dumps(data))
            self.assertNotIn('Unverified investigator text',json.dumps(data))
            return {'choices':[{'message':{'role':'assistant','content':'The £120 payment is pending.'}}]}
        answer,trace=MultiAgentAssistant('customer_001',investigation_transport=investigator,writer_transport=writer).ask('Status?')
        self.assertIn('pending',answer);self.assertEqual(trace[-2]['type'],'handoff')
    def test_writer_tool_request_is_rejected(self):
        def investigator(_):return {'choices':[{'message':{'role':'assistant','content':'No data.'}}]}
        def writer(_):return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'x'}]}}]}
        with self.assertRaises(RuntimeError): MultiAgentAssistant('customer_001',investigation_transport=investigator,writer_transport=writer).ask('Status?')

    def test_handoff_preserves_policy_and_unknown_without_inventing_a_link(self):
        from bank.multi_agent import build_handoff
        policy={'id':'statements-v2','effective_from':'2027-01-01','effective_to':None,'text':'Do not assume an unmarked payment has been allocated.'}
        handoff=build_handoff('How much counts?', [{'type':'tool','name':'search_policies','arguments':{'query':'statement'},'result':[policy]}])
        self.assertEqual(handoff['records'][0]['data'],policy)
        self.assertIn('unknown allocation',handoff['unknowns'][0])
    def test_incomplete_evidence_is_explicit(self):
        from bank.multi_agent import build_handoff
        h=build_handoff('What is due?', [{'type':'tool','name':'statements','arguments':{},'result':[]}])
        self.assertTrue(any('No records' in x for x in h['unknowns']))
    def test_pending_handoff_preserves_uncertainty(self):
        from bank.multi_agent import build_handoff
        h=build_handoff('Was it sent?',[{'type':'tool','name':'payments','arguments':{},'result':[{'id':'p','status':'pending'}]}])
        self.assertTrue(any('sent status is not established' in x for x in h['unknowns']))
