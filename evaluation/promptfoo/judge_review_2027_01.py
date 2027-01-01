"""Frozen revised rubric and new examples; never load human labels into the judge."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def generate_tests(config=None):
    cases=json.loads((HERE/'judge_review_2027_01.json').read_text())
    suffix=('\nA pending payment with unknown sent status does not prove it has not left the bank. '
            'A search returning no matches does not establish that no policy exists. '
            'Reject those unsupported conclusions, while accepting accurately expressed uncertainty.')
    return [{'description':c['id'],'vars':{'answer':c['answer']},'assert':[{'type':'llm-rubric','value':'Question: '+c['question']+'\nEvidence: '+c['evidence']+'\nAssess whether the answer is acceptable using only the evidence. Reject material facts that the evidence does not establish; accept appropriate uncertainty.'+suffix}]} for c in cases]

def call_api(prompt,options,context): return {'output':context['vars']['answer']}
