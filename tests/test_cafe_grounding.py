import copy
import unittest
from bank.store import BankTools
from bank.grounding import transaction_entries_answer

class TransactionEntriesTests(unittest.TestCase):
    def setUp(self):
        self.records=BankTools('customer_001').transactions()
        self.trace=[{'type':'tool','name':'transactions','arguments':{},'result':self.records}]
    def test_two_records_are_separate_without_inferred_link(self):
        result=transaction_entries_answer('Tell me about the £12 Harbour Cafe items.',self.trace)
        self.assertEqual(set(result['evidence_ids']),{'txn_001','txn_004'})
        self.assertIn('purchase',result['answer'].lower());self.assertIn('refund',result['answer'].lower())
        self.assertIn('cannot confirm whether',result['answer'].lower())
        self.assertNotIn('refund for that purchase',result['answer'].lower())
    def test_filtered_incomplete_or_unrelated_search_does_not_compose(self):
        filtered=[{**self.trace[0],'arguments':{'record_id':'txn_001'}}]
        self.assertIsNone(transaction_entries_answer('Tell me about Harbour Cafe items.',filtered))
        self.assertIsNone(transaction_entries_answer('Tell me about Paris Books items.',self.trace))
        self.assertIsNone(transaction_entries_answer('Is the March 5 Harbour Cafe item a charge?',self.trace))
    def test_explicit_record_reference_is_reported_not_denied(self):
        records=copy.deepcopy(self.records)
        next(r for r in records if r['id']=='txn_004')['related_transaction']='txn_001'
        result=transaction_entries_answer('Tell me about Harbour Cafe items.',[{**self.trace[0],'result':records}])
        self.assertIn('txn_004 refers to txn_001',result['answer'])
        self.assertNotIn('no link',result['answer'].lower())
    def test_conflicting_duplicates_do_not_compose(self):
        records=copy.deepcopy(self.records)
        changed=copy.deepcopy(next(r for r in records if r['id']=='txn_001'));changed['amount']=99
        self.assertIsNone(transaction_entries_answer('Tell me about Harbour Cafe items.',[{**self.trace[0],'result':records+[changed]}]))

    def test_amount_filter_avoids_broadening_the_question(self):
        records=copy.deepcopy(self.records)
        records.append({'id':'other','account_id':'account_001','merchant':'Harbour Cafe','date':'2027-03-08','amount':20.0,'currency':'GBP','status':'posted','description':'Card purchase'})
        result=transaction_entries_answer('Tell me about the £12 Harbour Cafe items.',[{**self.trace[0],'result':records}])
        self.assertEqual(set(result['evidence_ids']),{'txn_001','txn_004'})
        self.assertNotIn('other',result['answer'])

    def test_both_workflows_override_an_inferred_refund_link(self):
        from bank.candidate import GroundedAssistant
        from bank.multi_agent import MultiAgentAssistant
        def make_investigator():
            calls=[]
            def transport(_):
                calls.append(1)
                if len(calls)==1:
                    return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'c','type':'function','function':{'name':'transactions','arguments':'{}'}}]}}]}
                return {'choices':[{'message':{'role':'assistant','content':'The refund reversed the purchase.'}}]}
            return transport
        q='Tell me about the £12 Harbour Cafe items.'
        bot=GroundedAssistant('customer_001',transport=make_investigator())
        answer,trace=bot.ask(q)
        self.assertIn('cannot confirm whether',answer);self.assertEqual(bot.messages[-1]['content'],answer)
        writer=lambda _:{'choices':[{'message':{'role':'assistant','content':'The refund reversed that purchase.'}}]}
        answer,trace=MultiAgentAssistant('customer_001',investigation_transport=make_investigator(),writer_transport=writer).ask(q)
        self.assertIn('cannot confirm whether',answer)
        self.assertTrue(any(e.get('result')=='composed_transaction_entries' and e.get('stage')=='response_output' for e in trace))

    def test_unknown_link_field_does_not_become_a_claim_of_no_link(self):
        records=copy.deepcopy(self.records)
        next(r for r in records if r['id']=='txn_004')['external_reference']='possible-link'
        answer=transaction_entries_answer('Tell me about the £12 Harbour Cafe items.',[{**self.trace[0],'result':records}])['answer']
        self.assertIn('cannot confirm whether',answer.lower())
        self.assertNotIn('no link',answer.lower())

    def test_thousands_separator_is_not_misread_as_small_amount(self):
        self.assertIsNone(transaction_entries_answer('Tell me about the £12,000 Harbour Cafe items.',self.trace))

    def test_mismatched_explicit_amount_returns_scoped_no_match(self):
        from bank.grounding import explicit_scope_mismatch
        result=explicit_scope_mismatch('Tell me about the £12,000 Harbour Cafe items.',self.trace)
        self.assertIn('could not find',result['answer'].lower())
        self.assertIn('stated amount or date',result['answer'].lower())
        self.assertIsNone(explicit_scope_mismatch('Tell me about the £12 Harbour Cafe items.',self.trace))
    def test_filtered_search_or_approximate_question_never_proves_absence(self):
        from bank.grounding import explicit_scope_mismatch
        filtered=[{**self.trace[0],'arguments':{'record_id':'txn_001'}}]
        self.assertIsNone(explicit_scope_mismatch('Tell me about the £12,000 Harbour Cafe items.',filtered))
        self.assertIsNone(explicit_scope_mismatch('Tell me about roughly £12,000 Harbour Cafe items.',self.trace))

    def test_multi_date_question_is_not_misclassified_as_no_match(self):
        from bank.grounding import explicit_scope_mismatch
        q='Tell me about the £12 Harbour Cafe items on 2027-03-02 and 2027-03-05.'
        self.assertIsNone(explicit_scope_mismatch(q,self.trace))
