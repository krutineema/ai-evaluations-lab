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
