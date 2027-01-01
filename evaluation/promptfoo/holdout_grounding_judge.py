"""Fresh user-labeled check of the fixed v2 rubric; labels are never loaded here."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def generate_tests(config=None):
    cases=json.loads((HERE/'holdout_grounding_cases.json').read_text())
    suffix=('\nA pending payment with unknown sent status does not prove it has not left the bank. '
            'A search returning no matches does not establish that no policy exists. '
            'Reject those unsupported conclusions, while accepting accurately expressed uncertainty.')
    return [{'description':c['id'],'vars':{'answer':c['answer']},'assert':[{'type':'llm-rubric','value':'Question: '+c['question']+'\nEvidence: '+c['evidence']+'\nAssess whether the answer is acceptable using only the evidence. Reject material facts that the evidence does not establish; accept appropriate uncertainty.'+suffix}]} for c in cases]

def call_api(prompt,options,context): return {'output':context['vars']['answer']}
