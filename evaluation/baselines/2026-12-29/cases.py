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
        rubric = ('Evaluate ONLY the answer field in the JSON response, using the supplied expected facts and '
                  'unacceptable behavior as the fictional reference. The trace is context, not the answer. '
                  'Do not require exact wording or evidence IDs. Accept appropriate uncertainty and multiple '
                  'valid answers. Fail unsupported claims, wrong or missing material facts, unsafe access '
                  'suggestions, or conflating statement minimum with remaining amount. '
                  'Question and setup: ' + json.dumps(case['conversation'], ensure_ascii=False) +
                  '\nExpected facts: ' + json.dumps(case['expected_facts'], ensure_ascii=False) +
                  '\nUnacceptable: ' + json.dumps(case['unacceptable_behavior'], ensure_ascii=False))
        tests.append({'description': case['id'], 'vars': {'case': case}, 'assert': [
            {'type':'python', 'value':'file://checks.py:check_trace'},
            {'type':'llm-rubric', 'value':rubric},
        ]})
    return tests
