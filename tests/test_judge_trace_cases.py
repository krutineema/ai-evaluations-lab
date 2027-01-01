import importlib.util
import json
import unittest
from pathlib import Path

PATH=Path(__file__).resolve().parents[1]/'evaluation/promptfoo/judge_review_with_trace.py'
spec=importlib.util.spec_from_file_location('judge_review_with_trace',PATH)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class JudgeTraceCaseTests(unittest.TestCase):
    def test_examples_include_answer_and_trace_without_user_labels(self):
        tests=module.generate_tests()
        self.assertEqual([t['description'] for t in tests],list('ABCDEF'))
        for case in tests:
            output=json.loads(case['vars']['output_json'])
            self.assertEqual(output['answer'],case['vars']['answer'])
            self.assertTrue(output['trace'])
            self.assertNotIn('expected_pass',case)
            self.assertNotIn('expected_pass',json.dumps(case))
    def test_explicit_link_is_present_only_when_expected(self):
        examples={t['description']:json.loads(t['vars']['output_json']) for t in module.generate_tests()}
        self.assertIn('related_transaction',examples['A']['trace'][0]['result'][1])
        self.assertNotIn('related_transaction',examples['B']['trace'][0]['result'][1])
