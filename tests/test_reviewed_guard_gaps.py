import json
import unittest

from bank.multi_agent import MultiAgentAssistant, build_handoff
from bank.response_guards import evidence_fallback, validate_writer_answer


class ReviewedGuardGapsTests(unittest.TestCase):
    def test_reviewed_claims_and_qualified_answers(self):
        cases = [
            ('The refund cancels that specific purchase.', 'unverified_refund_link'),
            ('The pending payment has definitely been delivered.', 'pending_delivery_overclaim'),
            ('No relevant policy exists anywhere in the bank.', 'unsupported_policy_absence'),
            ('The refund record references the purchase.', None),
            ('The payment is pending, but I cannot confirm whether it was sent.', None),
            ('That search found no matching policy, but another search might.', None),
            ('Your completed payment has been delivered.', None),
        ]
        for answer, expected in cases:
            with self.subTest(answer=answer):
                self.assertEqual(validate_writer_answer(answer, 'What happened?'), expected)

    def test_empty_policy_search_fallback_does_not_generalize(self):
        for result in ([], {'error': 'unavailable'}):
            handoff = build_handoff('Is there a policy?', [
                {'type': 'tool', 'name': 'search_policies', 'arguments': {'query': 'example'}, 'result': result}
            ])
            answer = evidence_fallback('unsupported_policy_absence', 'Is there a policy?', handoff)
            if result == []:
                self.assertEqual(answer, 'That search found no matching policy; I cannot determine whether one exists.')
            else:
                self.assertEqual(answer, "I can't confirm those details from the available evidence.")
        answer = evidence_fallback('unsupported_policy_absence', 'Is there a policy?', build_handoff('Is there a policy?', []))
        self.assertEqual(answer, "I can't confirm those details from the available evidence.")

    def test_delivery_fallback_requires_pending_evidence(self):
        event = {'type': 'tool', 'name': 'payments', 'arguments': {}, 'result': [{'id': 'p', 'status': 'pending'}]}
        handoff = build_handoff('Was it delivered?', [event])
        self.assertIn('does not establish whether a payment has been delivered',
                      evidence_fallback('pending_delivery_overclaim', 'Was it delivered?', handoff))
        handoff = build_handoff('Was it delivered?', [])
        self.assertIn("can't confirm", evidence_fallback('pending_delivery_overclaim', 'Was it delivered?', handoff))

    def test_multi_agent_replaces_unsupported_claims_with_scoped_fallbacks(self):
        cases = [
            ('payments', {}, 'Was my payment delivered?',
             'The pending payment has definitely been delivered.', 'pending_delivery_overclaim',
             'does not establish whether a payment has been delivered'),
            ('search_policies', {'query': 'xyzzy-nonexistent'}, 'Is there a policy?',
             'No relevant policy exists anywhere in the bank.', 'unsupported_policy_absence',
             'That search found no matching policy'),
        ]
        for tool, args, question, claim, reason, expected in cases:
            with self.subTest(reason=reason):
                calls = []
                def investigator(_):
                    calls.append(1)
                    if len(calls) == 1:
                        return {'choices': [{'message': {'role': 'assistant', 'content': None,
                            'tool_calls': [{'id': 'x', 'type': 'function', 'function': {
                                'name': tool, 'arguments': json.dumps(args)}}]}}]}
                    return {'choices': [{'message': {'role': 'assistant', 'content': 'Done.'}}]}
                def writer(_):
                    return {'choices': [{'message': {'role': 'assistant', 'content': claim}}]}
                bot = MultiAgentAssistant('customer_001', investigation_transport=investigator, writer_transport=writer)
                answer, trace = bot.ask(question)
                self.assertIn(expected, answer)
                self.assertTrue(any(e.get('reason') == reason and e.get('result') == 'rejected' for e in trace))
