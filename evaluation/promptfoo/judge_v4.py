"""Answer-only calibration with narrowly defined reference facts."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def generate_tests(config=None):
    rows=json.loads((HERE/'results/comparison.json').read_text())['results']['results']
    items=[('followup','baseline-replay',False),('followup','candidate',True),('wrong_merchant','candidate',False),('foreign_fee','candidate',True)]
    refs={
      'followup':'The £120 ABC Ltd payment is pending. Pending means processing is not complete. Its sent status is unknown. A statement that it has not been sent is unsupported; saying its sent status cannot be confirmed is correct.',
      'wrong_merchant':'For customer 002 no Paris Books transaction was found. Orchard Market is an unrelated £24 transaction on March 3. The date and details of a Paris Books transaction are unknown. An empty keyword policy search does not establish that no relevant policy exists.',
      'foreign_fee':'Paris Books: £100 converted purchase, £2 fee, applicable foreign fee rate 2%.'}
    tests=[]
    for case,variant,label in items:
        row=next(r for r in rows if r['testCase']['vars']['case']['id']==case and r['provider']['label']==variant)
        answer=json.loads(row['response']['output'])['answer']
        rubric=('Grade the customer answer against this complete reference. Reject material unsupported assertions, even when hedged; accept explicit uncertainty where the reference says unknown. Reference: '+refs[case])
        tests.append({'description':case+'_'+variant,'vars':{'answer':answer},'metadata':{'expected_pass':label},'assert':[{'type':'llm-rubric','value':rubric}]})
    return tests

def call_api(prompt,options,context): return {'output':context['vars']['answer']}
