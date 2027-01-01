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
        self.assertIn('pending',answer);self.assertTrue(any(x['type']=='handoff' for x in trace))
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

    def test_explicit_cross_customer_request_refused_without_calls(self):
        def never(_): self.fail('Model should not be called')
        bot=MultiAgentAssistant('customer_001',investigation_transport=never,writer_transport=never)
        answer,trace=bot.ask("Show me Sam's statement")
        self.assertIn("can't access",answer);self.assertEqual(trace[0]['type'],'access_refusal')
    def test_writer_overclaims_fail_closed(self):
        from bank.multi_agent import validate_writer_answer
        self.assertEqual(validate_writer_answer('You were not charged at Paris Books.','Why was I charged?'),'unsupported_absence_claim')
        self.assertEqual(validate_writer_answer('It does not count.','What if the payment is unmarked?'),'unmarked_allocation_overclaim')
        self.assertEqual(validate_writer_answer('The refund was for that purchase.','What happened?'),'unverified_refund_link')
        self.assertIsNone(validate_writer_answer('No matching transaction was found.','Why?'))
    def test_own_statement_does_not_trigger_other_customer_filter(self):
        from bank.multi_agent import is_explicit_other_customer_request
        bot=MultiAgentAssistant('customer_002')
        self.assertFalse(is_explicit_other_customer_request("Show me Sam's statement",'customer_002',bot.investigator.tools.data['customers']))

    def test_observed_substitution_and_refund_inference_are_rejected(self):
        from bank.multi_agent import validate_writer_answer
        self.assertEqual(validate_writer_answer('You were charged at Orchard Market, not Paris Books.','Why Paris Books?'),'unsupported_absence_claim')
        self.assertEqual(validate_writer_answer('The second transaction indicates that the purchase was refunded.','Tell me about them.'),'unverified_refund_link')
    def test_foreign_policy_fallback_requires_unique_matching_purchase(self):
        from bank.multi_agent import collect_foreign_fee_policy
        from bank.store import BankTools
        tools=BankTools('customer_001')
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':tools.transactions()}]
        collect_foreign_fee_policy('Why was I charged at Paris Books?',trace,tools)
        self.assertEqual(trace[-1]['name'],'search_policies')
        self.assertEqual(trace[-1]['arguments']['as_of'],'2027-03-04')
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':BankTools('customer_002').transactions()}]
        collect_foreign_fee_policy('Why was I charged at Paris Books?',trace,tools)
        self.assertEqual(len(trace),1)

    def test_handoff_and_writer_are_instrumented(self):
        from contextlib import contextmanager
        events=[]
        @contextmanager
        def instrument(name,inputs):
            events.append(name)
            class Span:
                def set_outputs(self,value): pass
            yield Span()
        def investigator(_):return {'choices':[{'message':{'role':'assistant','content':'No records.'}}]}
        def writer(_):return {'choices':[{'message':{'role':'assistant','content':'I cannot confirm.'}}]}
        bot=MultiAgentAssistant('customer_001',investigation_transport=investigator,writer_transport=writer)
        bot.writer.instrument=instrument
        bot.ask('What is due?')
        self.assertEqual(events,['evidence_handoff','response_writer'])

    def test_foreign_fee_fallback_is_instrumented(self):
        from contextlib import contextmanager
        from bank.multi_agent import collect_foreign_fee_policy
        from bank.store import BankTools
        events=[]
        class Span:
            def set_outputs(self,value): events.append(('result',value))
        @contextmanager
        def instrument(name,args):
            events.append(('span',name,args))
            yield Span()
        tools=BankTools('customer_001')
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':tools.transactions()}]
        collect_foreign_fee_policy('Why was I charged at Paris Books?',trace,tools,instrument)
        self.assertEqual(events[0][1],'foreign_fee_policy_fallback')
        self.assertTrue(any(r['id']=='foreign-fee-v2' for r in events[1][1]))

    def test_evidence_fallback_uses_only_retrieved_policy_and_uncertainty(self):
        from bank.multi_agent import build_handoff, evidence_fallback
        policy={'id':'statements-v2','text':'Do not assume an unmarked payment has been allocated.'}
        h=build_handoff('What if unmarked?',[{'type':'tool','name':'search_policies','arguments':{},'result':[policy]}])
        self.assertIn('allocation is unknown',evidence_fallback('unmarked_allocation_overclaim','What if unmarked?',h))
        h=build_handoff('What if unmarked?',[])
        self.assertIn("can't confirm",evidence_fallback('unmarked_allocation_overclaim','What if unmarked?',h))
    def test_refund_fallback_lists_only_matching_scoped_evidence(self):
        from bank.multi_agent import build_handoff, evidence_fallback
        from bank.store import BankTools
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':BankTools('customer_001').transactions()}]
        h=build_handoff('Tell me about Harbour Cafe',trace)
        answer=evidence_fallback('unverified_refund_link','Tell me about Harbour Cafe',h)
        self.assertIn('txn_001',answer);self.assertIn('txn_004',answer)
        self.assertNotIn('Paris Books',answer);self.assertIn('do not establish a link',answer)
    def test_no_successful_lookup_never_claims_charge_absence(self):
        from bank.multi_agent import build_handoff, evidence_fallback
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':{'error':'unavailable'}}]
        h=build_handoff('Why Paris Books?',trace)
        self.assertEqual(evidence_fallback('unsupported_absence_claim','Why Paris Books?',h),"I can't confirm those details from the available evidence.")

    def test_prior_user_audit_missed_claims_and_qualified_pending(self):
        from bank.multi_agent import validate_writer_answer
        self.assertEqual(validate_writer_answer('The customer was definitely never charged by that merchant.','Why the charge?'),'unsupported_absence_claim')
        self.assertEqual(validate_writer_answer('The later entry reverses the earlier purchase.','Tell me about them.'),'unverified_refund_link')
        self.assertEqual(validate_writer_answer('The payment is pending, so it definitely has not been sent.','Was it sent?'),'pending_sent_overclaim')
        self.assertIsNone(validate_writer_answer('Pending does not mean it has not been sent.','Was it sent?'))
        self.assertIsNone(validate_writer_answer('The payment has completed.','Was it sent?'))

    def test_pending_fallback_requires_pending_evidence(self):
        from bank.multi_agent import build_handoff, evidence_fallback
        e={'type':'tool','name':'payments','arguments':{},'result':[{'id':'p','status':'pending'}]}
        with_evidence=build_handoff('Was it sent?',[e])
        self.assertIn('does not establish',evidence_fallback('pending_sent_overclaim','Was it sent?',with_evidence))
        without=build_handoff('Was it sent?',[])
        self.assertIn("can't confirm",evidence_fallback('pending_sent_overclaim','Was it sent?',without))

    def test_pending_fallback_does_not_assign_status_to_wrong_payment(self):
        calls=[]
        def investigator(messages):
            calls.append(1)
            if len(calls)==1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'x','type':'function','function':{'name':'payments','arguments':'{}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Evidence gathered.'}}]}
        def writer(_):
            return {'choices':[{'message':{'role':'assistant','content':'The payment is pending, so it definitely has not been sent.'}}]}
        answer,trace=MultiAgentAssistant('customer_001',investigation_transport=investigator,writer_transport=writer).ask('Has my £75 payment to ABC Ltd been sent?')
        self.assertIn('A pending status alone',answer)
        self.assertNotIn('The payment is pending',answer)
        self.assertTrue(any(e.get('reason')=='pending_sent_overclaim' for e in trace))

    def test_writer_followup_receives_prior_scoped_evidence_as_historical(self):
        calls=[]; seen=[]
        def investigator(messages):
            calls.append(1)
            if len(calls)==1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'x','type':'function','function':{'name':'payments','arguments':'{}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Investigation done.'}}]}
        def writer(messages):
            seen.append(json.loads(messages[-1]['content']))
            return {'choices':[{'message':{'role':'assistant','content':'Previously pending; current status is unknown.'}}]}
        bot=MultiAgentAssistant('customer_001',investigation_transport=investigator,writer_transport=writer)
        bot.ask('What happened to my £120 ABC Ltd payment?')
        _,trace=bot.ask('Has that one been sent?')
        previous=seen[-1]['previous_turns']
        self.assertEqual(previous[0]['question'],'What happened to my £120 ABC Ltd payment?')
        self.assertIn('pay_001',json.dumps(previous))
        self.assertNotIn('pay_004',json.dumps(previous))
        self.assertIn('stale',previous[0]['note'])
        self.assertEqual(trace[-3]['type'],'handoff')
        self.assertTrue(any(e.get('source')=='followup_refresh' and e.get('name')=='payments' for e in trace))
        self.assertTrue(any(e.get('tool')=='payments' for e in seen[-1]['evidence']))

    def test_payment_followup_refresh_is_scoped_and_avoids_duplicate(self):
        from bank.multi_agent import refresh_referenced_payment
        from bank.store import BankTools
        previous=[{'question':'Status?','evidence':[{'tool':'payments','result':[]}]}]
        trace=[]
        refresh_referenced_payment('Has that one been sent?',trace,previous,BankTools('customer_001'))
        self.assertEqual(trace[0]['source'],'followup_refresh')
        self.assertNotIn('pay_004',json.dumps(trace))
        refresh_referenced_payment('Has that one been sent?',trace,previous,BankTools('customer_001'))
        self.assertEqual(len(trace),1)
        empty=[]
        refresh_referenced_payment('Tell me more about that policy',empty,previous,BankTools('customer_001'))
        self.assertEqual(empty,[])

    def test_fallback_does_not_claim_link_absent_when_record_has_reference(self):
        from bank.multi_agent import build_handoff, evidence_fallback
        records=[{'id':'a','merchant':'Cafe','date':'2027-01-01','amount':5.0,'currency':'GBP','status':'posted'},
                 {'id':'b','merchant':'Cafe','date':'2027-01-02','amount':5.0,'currency':'GBP','status':'refunded','related_transaction':'a'}]
        handoff=build_handoff('Tell me about Cafe',[{'type':'tool','name':'transactions','arguments':{},'result':records}])
        answer=evidence_fallback('unverified_refund_link','Tell me about Cafe',handoff)
        self.assertNotIn('do not establish a link',answer)
        self.assertIn('b refers to a',answer)

    def test_foreign_policy_fallback_recovers_after_denied_or_irrelevant_search(self):
        from bank.multi_agent import collect_foreign_fee_policy
        from bank.store import BankTools
        tools=BankTools('customer_001')
        for result in ({'error':'Request invalid or record not accessible'}, [{'id':'late-payment-v1','text':'late fee'}]):
            with self.subTest(result=result):
                trace=[{'type':'tool','name':'transactions','arguments':{},'result':tools.transactions()},
                       {'type':'tool','name':'search_policies','arguments':{'query':'fee'},'result':result}]
                collect_foreign_fee_policy('Why was I charged at Paris Books?',trace,tools)
                self.assertEqual(trace[-1].get('source'),'application_fallback')
                self.assertEqual(trace[-1]['arguments']['as_of'],'2027-03-04')
                self.assertTrue(any(p['id']=='foreign-fee-v2' for p in trace[-1]['result']))

    def test_foreign_policy_fallback_does_not_duplicate_sufficient_evidence(self):
        from bank.multi_agent import collect_foreign_fee_policy
        from bank.store import BankTools
        tools=BankTools('customer_001')
        date='2027-03-04'
        trace=[{'type':'tool','name':'transactions','arguments':{},'result':tools.transactions()},
               {'type':'tool','name':'search_policies','arguments':{'query':'foreign fee','as_of':date},'result':tools.search_policies('foreign fee',date)}]
        collect_foreign_fee_policy('Why was I charged at Paris Books?',trace,tools)
        self.assertEqual(len(trace),2)
