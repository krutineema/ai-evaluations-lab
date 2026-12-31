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
