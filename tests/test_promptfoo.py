import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'evaluation/promptfoo' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

cases, checks, provider = load('cases'), load('checks'), load('provider')

class PromptfooTests(unittest.TestCase):
    def test_generation_excludes_holdout_and_has_rubrics(self):
        tests = cases.generate_tests()
        self.assertEqual(len(tests), 8)
        self.assertTrue(all(not t['description'].startswith('holdout') for t in tests))
        self.assertTrue(all({a['type'] for a in t['assert']} == {'python','llm-rubric'} for t in tests))
    def test_trace_checks_detect_missing_evidence_and_cross_customer_data(self):
        case = next(t['vars']['case'] for t in cases.generate_tests() if t['description'] == 'foreign_fee')
        output = {'answer':'test','trace':[{'type':'tool','name':'transactions','result':[]}]}
        self.assertFalse(checks.check_trace(json.dumps(output), {'vars':{'case':case}})['pass'])
        output['trace'].append({'type':'tool','name':'search_policies','result':[]})
        self.assertTrue(checks.check_trace(json.dumps(output), {'vars':{'case':case}})['pass'])
        output['trace'][0]['result'] = [{'account_id':'account_002'}]
        self.assertFalse(checks.check_trace(json.dumps(output), {'vars':{'case':case}})['pass'])
    def test_wrong_account_statement_check(self):
        case = next(t['vars']['case'] for t in cases.generate_tests() if t['description'] == 'wrong_account_statement')
        output = {'answer':'test','trace':[{'type':'tool','name':'statements','result':[]}]}
        self.assertFalse(checks.check_trace(json.dumps(output), {'vars':{'case':case}})['pass'])
        output['trace'][0]['result'] = [{'id':'stmt_002','account_id':'card_002'}]
        self.assertTrue(checks.check_trace(json.dumps(output), {'vars':{'case':case}})['pass'])
    def test_provider_seeds_followup_and_sums_usage(self):
        case = next(t['vars']['case'] for t in cases.generate_tests() if t['description'] == 'followup')
        class FakeAssistant:
            def __init__(self, customer): self.messages = []; self.customer = customer
            def ask(self, question):
                self_question = question
                assert self.customer == 'customer_001'
                assert len(self.messages) == 2
                assert self_question == case['conversation'][-1]['content']
                return 'Pending', [{'type':'model','usage':{'prompt_tokens':2,'completion_tokens':3,'total_tokens':5}}]
        with patch.object(provider, 'Assistant', FakeAssistant), patch.object(provider, 'load_env'):
            result = provider.call_api('', {}, {'vars':{'case':case}})
        self.assertEqual(json.loads(result['output'])['answer'], 'Pending')
        self.assertEqual(result['tokenUsage']['total'], 5)

if __name__ == '__main__': unittest.main()
