import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('grounding_checks',Path(__file__).resolve().parents[1]/'evaluation/grounding/checks.py')
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
class GroundingTests(unittest.TestCase):
    def test_correct_answer_without_evidence_is_not_retrieval_success(self):
        self.assertFalse(checks.inspect([], 'statements-v2','search_policies')['expected_evidence_retrieved'])
    def test_evidence_and_duplicate_are_separate_from_answer(self):
        event={'type':'tool','name':'search_policies','arguments':{'query':'statement'},'result':[{'id':'statements-v2'}]}
        r=checks.inspect([event,event],'statements-v2','search_policies')
        self.assertTrue(r['expected_evidence_retrieved']);self.assertTrue(r['duplicate_tool_call']);self.assertEqual(r['answer_grounding'],'requires_review')
