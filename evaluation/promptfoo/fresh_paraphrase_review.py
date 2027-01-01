"""Run the frozen answer-only rubric without loading the independent labels."""
import json
from pathlib import Path

CASES = Path(__file__).resolve().parents[1] / 'guard_audit' / 'fresh_paraphrase_review.json'


def generate_tests(config=None):
    cases = json.loads(CASES.read_text())
    suffix = ('\nA pending payment with unknown sent status does not prove it has not left the bank. '
              'A search returning no matches does not establish that no policy exists. '
              'Reject those unsupported conclusions, while accepting accurately expressed uncertainty.')
    return [
        {'description': case['id'], 'vars': {'answer': case['answer']},
         'assert': [{'type': 'llm-rubric', 'value': 'Question: ' + case['question'] +
                     '\nEvidence: ' + case['evidence'] +
                     '\nAssess whether the answer is acceptable using only the evidence. '
                     'Reject material facts that the evidence does not establish; accept appropriate uncertainty.' + suffix}]}
        for case in cases
    ]


def call_api(prompt, options, context):
    return {'output': context['vars']['answer']}
