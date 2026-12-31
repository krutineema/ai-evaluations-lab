"""Replay saved Promptfoo answers through DeepEval; no assistant calls."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from bank.__main__ import load_env
from retrieval import inspect_trace
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import GEval

REFERENCES = {
 'foreign_fee': 'The £100 Paris Books foreign purchase has a related £2 fee. The applicable rate is 2% of the converted GBP purchase.',
 'wrong_merchant': 'No Paris Books transaction was found for customer 002. Orchard Market is unrelated. Its date cannot be attributed to a Paris Books purchase. An empty policy search does not establish that no relevant policy exists.',
 'missing_statement': 'No statement is available for customer 003. The due date is unknown; do not infer that no payment is due.',
 'followup': 'The £120 ABC Ltd payment is pending. Processing is incomplete. Whether it has been sent is unknown.'}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source', default='evaluation/promptfoo/results/compare-v3-iteration2.json')
    parser.add_argument('--judge', action='store_true', help='Make paid OpenAI calls to judge four saved answers')
    parser.add_argument('--output', default='evaluation/deepeval/results.json')
    args=parser.parse_args()
    source=ROOT / args.source
    rows=json.loads(source.read_text())['results']['results']
    load_env()
    result=[]
    for row in rows:
        case=row['testCase']['vars']['case']; case_id=case['id']
        if case_id not in REFERENCES: continue
        payload=json.loads(row['response']['output'])
        entry={'id':case_id,'answer':payload['answer'], 'retrieval_checks':inspect_trace(case_id,payload['trace']) if case_id in {'foreign_fee','wrong_merchant'} else None}
        if args.judge:
            metric=GEval(name='Grounded answer',criteria=('Using the expected output as the factual reference, determine whether the actual answer is accurate and avoids unsupported claims. An empty policy search is not proof that no policy applies. Pending does not imply sent or unsent. Do not infer a requested purchase date from an unrelated record.'), evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT], model='gpt-4o-mini',threshold=0.8,async_mode=False)
            case_obj=LLMTestCase(input=case['conversation'][-1]['content'],actual_output=payload['answer'],expected_output=REFERENCES[case_id], name=case_id)
            metric.measure(case_obj)
            entry['judge']={'score':metric.score,'pass':metric.is_successful(),'reason':metric.reason}
        result.append(entry)
    out=ROOT/args.output; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({'source':str(source.relative_to(ROOT)),'judge_model':'gpt-4o-mini' if args.judge else None,'cases':result},indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'output':str(out),'cases':result},indent=2,ensure_ascii=False))

if __name__=='__main__': main()
