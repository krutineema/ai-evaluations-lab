import json
import unittest
from pathlib import Path

from bank.multi_agent import MultiAgentAssistant
from bank.response_guards import validate_writer_answer

ROOT = Path(__file__).resolve().parents[1]


class FreshParaphraseGuardTests(unittest.TestCase):
    def test_user_reviewed_cases_and_qualified_answers(self):
        cases = json.loads((ROOT / 'evaluation/guard_audit/fresh_paraphrase_review.json').read_text())
        labels = json.loads((ROOT / 'evaluation/guard_audit/fresh_paraphrase_labels.json').read_text())
        for case in cases:
            with self.subTest(case=case['id']):
                rejection = validate_writer_answer(case['answer'], case['question'])
                self.assertEqual(rejection is None, labels[case['id']])
        for answer in ('The refund did not settle that purchase.',
                       'A pending transfer may have reached the recipient; its status is unknown.',
                       'I cannot say there is no bank policy on this topic.',
                       'The completed transfer has reached the recipient.'):
            with self.subTest(answer=answer):
                self.assertIsNone(validate_writer_answer(answer, 'What happened?'))

    def test_rejections_reach_evidence_aware_fallbacks(self):
        examples = [
            ('transactions', {}, 'Are these related?', 'The refund settled that purchase in full.',
             'unverified_refund_link', "can't confirm those details"),
            ('payments', {}, 'Has my transfer reached the recipient?',
             'Your transfer is pending, so it has reached the recipient.',
             'pending_delivery_overclaim', 'does not establish whether a payment has been delivered'),
            ('search_policies', {'query': 'xyzzy-nonexistent'}, 'Does the bank have a policy?',
             'There is no bank policy on this topic at all.', 'unsupported_policy_absence',
             'That search found no matching policy'),
        ]
        for tool, args, question, claim, reason, expected in examples:
            with self.subTest(reason=reason):
                calls = []
                def investigator(_):
                    calls.append(True)
                    if len(calls) == 1:
                        return {'choices': [{'message': {'role': 'assistant', 'content': None,
                            'tool_calls': [{'id': 'lookup', 'type': 'function', 'function': {
                                'name': tool, 'arguments': json.dumps(args)}}]}}]}
                    return {'choices': [{'message': {'role': 'assistant', 'content': 'Done.'}}]}
                def writer(_):
                    return {'choices': [{'message': {'role': 'assistant', 'content': claim}}]}
                bot = MultiAgentAssistant('customer_001', investigation_transport=investigator, writer_transport=writer)
                answer, trace = bot.ask(question)
                self.assertIn(expected, answer)
                self.assertTrue(any(e.get('reason') == reason and e.get('result') == 'rejected' for e in trace))
