import unittest
from bank.store import BankTools
from bank.grounding import foreign_fee_answer

class ForeignFeeGroundingTests(unittest.TestCase):
    def setUp(self):
        self.tools=BankTools('customer_001')
        self.trace=[{'type':'tool','name':'transactions','arguments':{},'result':self.tools.transactions()},
                    {'type':'tool','name':'search_policies','arguments':{'query':'foreign fee','as_of':'2027-03-04'},'result':self.tools.search_policies('foreign fee','2027-03-04')}]
    def test_unique_evidence_produces_labeled_purchase_fee_and_policy(self):
        result=foreign_fee_answer('Why was I charged at Paris Books?',self.trace)
        self.assertIn('£100.00',result['answer']);self.assertIn('£2.00',result['answer']);self.assertIn('2%',result['answer'])
        self.assertEqual(set(result['evidence_ids']),{'txn_002','txn_003','foreign-fee-v2'})
    def test_missing_policy_ambiguous_transaction_and_wrong_date_abstain(self):
        self.assertIsNone(foreign_fee_answer('Why was I charged at Paris Books?',self.trace[:1]))
        wrong=[self.trace[0],{**self.trace[1],'arguments':{'query':'foreign fee','as_of':'2026-01-01'}}]
        self.assertIsNone(foreign_fee_answer('Why was I charged at Paris Books?',wrong))
        duplicate={**self.trace[0],'result':self.trace[0]['result']+[{'id':'other','merchant':'Paris Books','date':'2027-03-05','amount':25,'currency':'GBP','status':'posted','description':'Foreign card purchase'}]}
        self.assertIsNone(foreign_fee_answer('Why was I charged at Paris Books?',[duplicate,self.trace[1]]))
    def test_unrelated_and_inconsistent_fee_do_not_get_composed(self):
        self.assertIsNone(foreign_fee_answer('Why was I charged at Orchard Market?',self.trace))
        transactions=[dict(r,amount=3) if r['id']=='txn_003' else r for r in self.trace[0]['result']]
        self.assertIsNone(foreign_fee_answer('Why was I charged at Paris Books?',[{**self.trace[0],'result':transactions},self.trace[1]]))

    def test_single_and_multi_use_verified_answer_instead_of_model_claim(self):
        from bank.candidate import GroundedAssistant
        from bank.multi_agent import MultiAgentAssistant
        def make_investigator():
            calls=[]
            def transport(messages):
                calls.append(1)
                if len(calls)==1: name,args='transactions','{}'
                elif len(calls)==2: name,args='search_policies','{"query":"foreign transaction fee"}'
                else: return {'choices':[{'message':{'role':'assistant','content':'The fee was £2.'}}]}
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':str(len(calls)),'type':'function','function':{'name':name,'arguments':args}}]}}]}
            return transport
        single=GroundedAssistant('customer_001',transport=make_investigator())
        answer,trace=single.ask('Why was I charged at Paris Books?')
        self.assertIn('£100.00',answer); self.assertIn('txn_003',answer)
        self.assertEqual(single.messages[-1]['content'],answer)
        self.assertTrue(any(e.get('result')=='composed_foreign_fee' for e in trace))
        writer=lambda _:{'choices':[{'message':{'role':'assistant','content':'The fee was abroad.'}}]}
        answer,trace=MultiAgentAssistant('customer_001',investigation_transport=make_investigator(),writer_transport=writer).ask('Why was I charged at Paris Books?')
        self.assertIn('£100.00',answer);self.assertIn('txn_003',answer)
        self.assertTrue(any(e.get('result')=='composed_foreign_fee' for e in trace))

    def test_explicit_question_date_and_amount_cannot_be_ignored(self):
        q='Why was I charged £2 at Paris Books on 2027-03-05?'
        self.assertIsNone(foreign_fee_answer(q,self.trace))
        self.assertIsNone(foreign_fee_answer('Why was I charged £3 at Paris Books?',self.trace))
        self.assertIsNone(foreign_fee_answer('Why was I charged £2 at Paris Books on March 5?',self.trace))
        self.assertIsNotNone(foreign_fee_answer('Why was I charged £2 at Paris Books on March 4?',self.trace))

    def test_question_date_formats_and_combined_pound_amounts(self):
        self.assertIsNone(foreign_fee_answer('Why the £2 Paris Books fee in 2026?',self.trace))
        self.assertIsNone(foreign_fee_answer('Why the £2 Paris Books fee on 5 March?',self.trace))
        self.assertIsNone(foreign_fee_answer('Why the £2 Paris Books fee on 04/03/2027?',self.trace))
        self.assertIsNotNone(foreign_fee_answer('Why the £2 fee on my £100 Paris Books purchase on 4 March 2027?',self.trace))
        self.assertIsNone(foreign_fee_answer('Why the £2.999 Paris Books fee?',self.trace))

    def test_explicit_date_mismatch_produces_scoped_no_match_not_other_date(self):
        from bank.grounding import explicit_scope_mismatch
        result=explicit_scope_mismatch('Why was I charged £2 at Paris Books on 2027-03-05?',self.trace[:1])
        self.assertIn('could not find',result['answer'].lower())
        self.assertNotIn('2027-03-04',result['answer'])
        self.assertIsNone(explicit_scope_mismatch('Why was I charged £2 at Paris Books on 2027-03-04?',self.trace[:1]))
    def test_both_workflows_stop_on_mismatched_question_before_final_writer(self):
        from bank.candidate import GroundedAssistant
        from bank.multi_agent import MultiAgentAssistant
        def make_investigator():
            calls=[]
            def transport(_):
                calls.append(1)
                if len(calls)==1:
                    return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'a','type':'function','function':{'name':'transactions','arguments':'{}'}}]}}]}
                return {'choices':[{'message':{'role':'assistant','content':'You were charged on March 5.'}}]}
            return transport
        question='Why was I charged £2 at Paris Books on 2027-03-05?'
        bot=GroundedAssistant('customer_001',transport=make_investigator())
        answer,trace=bot.ask(question)
        self.assertIn('could not find',answer.lower());self.assertEqual(bot.messages[-1]['content'],answer)
        def never(_): self.fail('Writer should not receive a mismatched scope')
        answer,trace=MultiAgentAssistant('customer_001',investigation_transport=make_investigator(),writer_transport=never).ask(question)
        self.assertIn('could not find',answer.lower())
        self.assertFalse(any(e.get('name')=='search_policies' for e in trace))
