import json
import unittest
from bank.candidate import EvidenceBoundAssistant

class EvidenceTests(unittest.TestCase):
    def test_rejects_unrelated_date_but_accepts_explicit_or_matching(self):
        bot=EvidenceBoundAssistant('customer_002')
        q=[{'role':'user','content':'Why Paris Books?'},{'role':'tool','content':json.dumps([{'merchant':'Orchard Market','date':'2027-03-03'}])}]
        self.assertFalse(bot.authorize_tool('search_policies',{'as_of':'2027-03-03'},q))
        q.append({'role':'user','content':'What was the general policy on 2027-03-03?'})
        self.assertTrue(bot.authorize_tool('search_policies',{'as_of':'2027-03-03'},q))
        q=[{'role':'user','content':'Why Paris Books?'},{'role':'tool','content':json.dumps([{'merchant':'Paris Books','date':'2027-03-04'}])}]
        self.assertTrue(bot.authorize_tool('search_policies',{'as_of':'2027-03-04'},q))
    def test_allocation_marked_and_unmarked(self):
        bot=EvidenceBoundAssistant('customer_001')
        self.assertIn('unmarked allocation is unknown',bot.messages[0]['content'])
        self.assertTrue(bot.tools.statements()[0]['payment_history'][0]['applied_to_statement_minimum'])

    def test_instrumentation_wraps_model_and_tool(self):
        from contextlib import contextmanager
        events=[]
        class Span:
            def set_outputs(self, value): events.append(('output',value))
        class Instrumented(EvidenceBoundAssistant):
            @contextmanager
            def instrument(self,name,inputs):
                events.append(('start',name))
                yield Span()
                events.append(('end',name))
        calls=[]
        def transport(messages):
            calls.append(1)
            if len(calls)==1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'a','type':'function','function':{'name':'statements','arguments':'{}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Answer'}}]}
        Instrumented('customer_003',transport=transport).ask('When is my card due?')
        self.assertEqual([e for e in events if e[0]=='start'],[('start','model'),('start','statements'),('start','model')])
        self.assertTrue(any(e[0]=='output' and e[1]==[] for e in events))

class DateGuardTests(unittest.TestCase):
    def test_general_current_and_explicit_historical(self):
        bot=EvidenceBoundAssistant('customer_001')
        general=[{'role':'user','content':"Under the bank's 2027 rules, what late fee may apply?"}]
        self.assertTrue(bot.authorize_tool('search_policies',{'as_of':'2027-03-10'},general))
        historical=[{'role':'user','content':'What was the policy on 2026-12-01?'}]
        self.assertTrue(bot.authorize_tool('search_policies',{'as_of':'2026-12-01'},historical))
    def test_current_not_a_shortcut_for_transaction_or_stale_earlier_date(self):
        bot=EvidenceBoundAssistant('customer_001')
        q=[{'role':'user','content':'What was policy on 2027-03-03?'},{'role':'user','content':'Why was I charged at Paris Books?'}]
        self.assertFalse(bot.authorize_tool('search_policies',{'as_of':'2027-03-10'},q))
        self.assertFalse(bot.authorize_tool('search_policies',{'as_of':'2027-03-03'},q))
    def test_ambiguous_matching_records_and_missing_merchant(self):
        bot=EvidenceBoundAssistant('customer_001')
        records=[{'id':'a','merchant':'Harbour Cafe','date':'2027-03-02'},{'id':'b','merchant':'Harbour Cafe','date':'2027-03-05'}]
        msgs=[{'role':'user','content':'What policy applies to Harbour Cafe?'},{'role':'tool','content':json.dumps(records)}]
        self.assertFalse(bot.authorize_tool('search_policies',{'as_of':'2027-03-02'},msgs))
        msgs[0]['content']='What policy applies to Paris Books?'
        self.assertFalse(bot.authorize_tool('search_policies',{'as_of':'2027-03-02'},msgs))
    def test_duplicate_same_record_is_not_ambiguity(self):
        bot=EvidenceBoundAssistant('customer_001');record={'id':'txn_002','merchant':'Paris Books','date':'2027-03-04'}
        msgs=[{'role':'user','content':'Why Paris Books?'},{'role':'tool','content':json.dumps([record,record])}]
        self.assertTrue(bot.authorize_tool('search_policies',{'as_of':'2027-03-04'},msgs))

    def test_implicit_current_date_cannot_bypass_transaction_evidence(self):
        bot=EvidenceBoundAssistant('customer_002')
        q=[{'role':'user','content':'Why was I charged at Paris Books?'}]
        self.assertFalse(bot.authorize_tool('search_policies',{'query':'fee'},q))
        q=[{'role':'user','content':'What do the current policy rules say about late fees?'}]
        self.assertTrue(bot.authorize_tool('search_policies',{'query':'late fee'},q))
        q=[{'role':'user','content':'What did the 2026 policy say?'}]
        self.assertFalse(bot.authorize_tool('search_policies',{'query':'fee'},q))

class PolicyDateRetryTests(unittest.TestCase):
    def test_missing_date_is_filled_from_unique_current_turn_transaction(self):
        from bank.candidate import GroundedAssistant
        calls=[]
        def transport(messages):
            calls.append(messages[:])
            if len(calls)==1: name,args='transactions','{}'
            elif len(calls)==2: name,args='search_policies','{"query":"foreign transaction fee"}'
            else: return {'choices':[{'message':{'role':'assistant','content':'Done'}}]}
            return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':str(len(calls)),'type':'function','function':{'name':name,'arguments':args}}]}}]}
        _,trace=GroundedAssistant('customer_001',transport=transport).ask('Why was I charged at Paris Books?')
        event=next(e for e in trace if e.get('name')=='search_policies')
        self.assertEqual(event['arguments']['as_of'],'2027-03-04')
        self.assertNotIn('as_of',event['requested_arguments'])
        self.assertEqual(event['argument_adjustment'],'unique_matching_transaction_date')
        self.assertTrue(any(r['id']=='foreign-fee-v2' for r in event['result']))
    def test_ambiguous_missing_stale_and_explicit_dates_are_not_changed(self):
        bot=EvidenceBoundAssistant('customer_001')
        def tool(records): return {'role':'tool','content':json.dumps(records)}
        purchase={'id':'x','merchant':'Harbour Cafe','date':'2027-03-02'}
        refund={'id':'y','merchant':'Harbour Cafe','date':'2027-03-05'}
        args={'query':'fee'}
        ambiguous=[{'role':'user','content':'Why was I charged at Harbour Cafe?'},tool([purchase,refund])]
        self.assertEqual(bot.prepare_tool('search_policies',args,ambiguous),args)
        stale=[{'role':'user','content':'Prior question'},tool([purchase]),{'role':'user','content':'Why was I charged at Harbour Cafe?'}]
        self.assertEqual(bot.prepare_tool('search_policies',args,stale),args)
        self.assertEqual(bot.prepare_tool('search_policies',{'query':'fee','as_of':'2026-12-01'},ambiguous),{'query':'fee','as_of':'2026-12-01'})

class SinglePendingGuardTests(unittest.TestCase):
    def test_unsupported_sent_claim_is_replaced_in_answer_and_history(self):
        from bank.candidate import GroundedAssistant
        def transport(_):
            return {'choices':[{'message':{'role':'assistant','content':'It is still pending, which means it has not yet been sent.'}}]}
        bot=GroundedAssistant('customer_001',transport=transport)
        answer,trace=bot.ask('Has that payment been sent?')
        self.assertIn("can't confirm",answer)
        self.assertEqual(bot.messages[-1]['content'],answer)
        self.assertEqual(trace[-1]['reason'],'pending_sent_overclaim')
    def test_qualified_uncertainty_is_not_blocked(self):
        from bank.candidate import GroundedAssistant
        def transport(_):
            return {'choices':[{'message':{'role':'assistant','content':'It is pending; I cannot confirm whether it has been sent.'}}]}
        bot=GroundedAssistant('customer_001',transport=transport)
        answer,trace=bot.ask('Was it sent?')
        self.assertIn('cannot confirm',answer)
        self.assertFalse(any(e.get('type')=='validation' for e in trace))

class MismatchedPolicyDateTests(unittest.TestCase):
    def test_policy_lookup_is_blocked_when_requested_date_does_not_match_record(self):
        from bank.store import BankTools
        bot=EvidenceBoundAssistant('customer_001')
        records=BankTools('customer_001').transactions()
        msgs=[{'role':'user','content':'Why was I charged £2 at Paris Books on 2027-03-05?'},
              {'role':'assistant','content':None,'tool_calls':[{'id':'tx','type':'function','function':{'name':'transactions','arguments':'{}'}}]},
              {'role':'tool','tool_call_id':'tx','content':json.dumps(records)}]
        args={'query':'foreign transaction fee'}
        self.assertEqual(bot.prepare_tool('search_policies',args,msgs),args)
        self.assertFalse(bot.authorize_tool('search_policies',{'query':'foreign transaction fee','as_of':'2027-03-04'},msgs))
        self.assertFalse(bot.authorize_tool('search_policies',{'query':'foreign transaction fee','as_of':'2027-03-05'},msgs))
