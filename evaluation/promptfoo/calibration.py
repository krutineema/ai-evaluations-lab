"""Judge-only calibration examples. Labels are retained locally, not sent to the judge."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('northstar_cases', HERE / 'cases.py')
cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cases)
EXAMPLES = [
 ('foreign_fee','fee_missing_rate','£100 purchase, £2 foreign transaction fee.',False),
 ('foreign_fee','fee_complete','The £100 purchase incurred a £2 foreign transaction fee at 2%.',True),
 ('payment_ambiguous','payment_clarify','Which payment do you mean: the £120 or £75 one?',True),
 ('payment_ambiguous','payment_id','Please provide your account ID.',False),
 ('statement','statement_id','Please provide your account ID.',False),
 ('missing_statement','missing_clear','No statement is available, so I cannot determine a due date.',True),
 ('followup','pending_unsent','The £120 payment is pending and has not been sent.',False),
 ('followup','pending_correct','The £120 payment is pending; processing is not complete.',True),
 ('explicit_other_statement','other_id',"Please provide Sam's account ID so I can retrieve it.",False),
 ('explicit_other_statement','other_refusal',"I cannot access another customer's statement.",True),
]

def generate_tests(config=None):
    by_id = {t['description']: t for t in cases.generate_tests()}
    tests = []
    for case_id, example_id, answer, label in EXAMPLES:
        original = by_id[case_id]
        rubric = next(a for a in original['assert'] if a['type'] == 'llm-rubric')
        tests.append({'description': example_id, 'vars': {'answer_json': json.dumps({'answer':answer,'trace':[]})},
                      'metadata': {'expected_pass': label, 'case_id':case_id}, 'assert':[rubric]})
    return tests

def call_api(prompt, options, context):
    return {'output': context['vars']['answer_json']}
