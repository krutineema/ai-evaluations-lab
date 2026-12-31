import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('retrieval',Path(__file__).resolve().parents[1]/'evaluation/deepeval/retrieval.py')
retrieval=importlib.util.module_from_spec(spec)
spec.loader.exec_module(retrieval)

class RetrievalTests(unittest.TestCase):
    def test_correct_foreign_evidence_and_date(self):
        trace=[{'type':'tool','name':'transactions','result':[{'id':'txn_002'},{'id':'txn_003'}]}, {'type':'tool','name':'search_policies','arguments':{'as_of':'2027-03-04'},'result':[{'id':'foreign-fee-v2'}]}]
        self.assertTrue(all(retrieval.inspect_trace('foreign_fee',trace).values()))
        trace[1]['arguments']['as_of']='2026-01-01'
        self.assertFalse(retrieval.inspect_trace('foreign_fee',trace)['policy_date'])
    def test_unrelated_policy_date_is_detected(self):
        trace=[{'type':'tool','name':'transactions','result':[{'merchant':'Orchard Market'}]},{'type':'tool','name':'search_policies','arguments':{'as_of':'2027-03-03'},'result':[]}]
        result=retrieval.inspect_trace('wrong_merchant',trace)
        self.assertTrue(result['no_paris_match'])
        self.assertFalse(result['no_unrelated_date_policy_search'])

    def test_no_records_without_a_search_is_not_evidence(self):
        self.assertFalse(retrieval.inspect_trace('wrong_merchant',[])['no_paris_match'])

    def test_statement_allocation_fixture_and_candidate(self):
        import json
        from bank.candidate import AllocationAssistant
        from bank.store import BankTools, ROOT
        statement=BankTools('customer_001').statements()[0]
        self.assertTrue(statement['payment_history'][0]['applied_to_statement_minimum'])
        self.assertEqual(statement['minimum_payment']-statement['payment_history'][0]['amount'],25)
        old=json.loads((ROOT/'data/versions/v1_0/fixtures.json').read_text())
        self.assertNotIn('applied_to_statement_minimum',old['statements'][0]['payment_history'][0])
        self.assertIn('explicitly marked as applied',AllocationAssistant('customer_001').messages[0]['content'])
