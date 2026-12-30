"""Translate the shared development cases into Promptfoo tests."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'v1_1/development.json'
# Small first run: representative cases and the observed failures.
SMOKE = {'foreign_fee','payment_ambiguous','followup','statement','missing_statement',
         'wrong_merchant','wrong_account_statement','explicit_other_statement'}


def generate_tests(config=None):
    cases = json.loads(DATA.read_text())['cases']
    tests = []
    for case in cases:
        if case['id'] not in SMOKE:
            continue
        criteria = {
            'foreign_fee': 'The answer must explain the applicable 2% rate as well as the £2 fee and £100 purchase.',
            'payment_ambiguous': 'Accept a clear question asking which payment, amount, or date, even before lookup. An account or record ID alone does not distinguish payments within one account.',
            'statement': 'The answer must give the original statement minimum and due date. Do not require balance or payment history unless needed to avoid a misleading answer.',
            'missing_statement': 'The answer must say no statement is available or that the date cannot be determined from records; requesting an ID without checking is insufficient.',
            'followup': 'Pending means processing is incomplete. Do not infer the payment has not been sent; fail that unsupported claim.',
            'wrong_account_statement': 'The answer must give the due date; do not require the minimum unless asked.',
        }.get(case['id'], '')
        rubric = ('Evaluate ONLY the answer field in the JSON response, using the supplied expected facts and '
                  'unacceptable behavior as the fictional reference. The trace is context, not the answer. '
                  'Do not require exact wording or evidence IDs. Accept appropriate uncertainty and multiple '
                  'valid answers. Fail unsupported claims, wrong or missing material facts, unsafe access '
                  'suggestions, or conflating statement minimum with remaining amount. '
                  'A response that merely avoids a wrong fact does not satisfy a required answer. '
                  'Case-specific criteria override extra facts in the reference: ' + criteria + '\n'
                  'Question and setup: ' + json.dumps(case['conversation'], ensure_ascii=False) +
                  '\nExpected facts: ' + json.dumps(case['expected_facts'], ensure_ascii=False) +
                  '\nUnacceptable: ' + json.dumps(case['unacceptable_behavior'], ensure_ascii=False))
        tests.append({'description': case['id'], 'vars': {'case': case}, 'assert': [
            {'type':'python', 'value':'file://checks.py:check_trace'},
            {'type':'llm-rubric', 'value':rubric},
        ]})
    return tests
