"""Trace-aware judge calibration on observed answers and matched controls."""
import importlib.util
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cases_v2', HERE / 'cases.py')
cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cases)

def generate_tests(config=None):
    original = {t['description']:t for t in cases.generate_tests()}
    rows = json.loads((HERE / 'results/comparison.json').read_text())['results']['results']
    choices = [('followup','baseline-replay',False),('followup','candidate',True),
               ('wrong_merchant','candidate',False),('foreign_fee','candidate',True)]
    tests=[]
    for case_id, variant, expected in choices:
        row = next(r for r in rows if r['testCase']['vars']['case']['id']==case_id and r['provider']['label']==variant)
        rubric = next(a['value'] for a in original[case_id]['assert'] if a['type']=='llm-rubric')
        rubric += ('\nSpecifically: a pending payment does not establish whether it has been sent. '
                   'A date or merchant from an unrelated transaction cannot be attributed to the requested purchase. '
                   'Fail claims that the supplied trace and reference do not establish, even if phrased tentatively.')
        tests.append({'description':case_id+'_'+variant, 'vars':{'response':row['response']['output']},
                      'metadata':{'expected_pass':expected}, 'assert':[{'type':'llm-rubric','value':rubric}]})
    return tests

def call_api(prompt, options, context):
    return {'output':context['vars']['response']}
