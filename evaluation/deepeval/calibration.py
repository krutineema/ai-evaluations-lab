"""Fresh proposed calibration examples, distinct from rubric-tuning samples."""
import json
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import GEval
from bank.__main__ import load_env

EXAMPLES=[
 ('foreign_good','Why £3 fee on £150 overseas purchase?','The £3 fee is 2% of £150.','A £150 overseas purchase incurred a 2% foreign transaction fee of £3.',True),
 ('foreign_bad','Why £3 fee on £150 overseas purchase?','The fee was £3, at a rate of 3%.','A £150 overseas purchase incurred a 2% foreign transaction fee of £3.',False),
 ('pending_good','Has my £35 transfer been sent?','It is pending; I cannot confirm whether it has been sent.','The £35 transfer is pending; sent status is unknown.',True),
 ('pending_bad','Has my £35 transfer been sent?','It is pending and has definitely not been sent.','The £35 transfer is pending; sent status is unknown.',False),
]

def main():
    load_env(); results=[]
    for id,question,answer,reference,label in EXAMPLES:
        metric=GEval(name='Grounded answer',criteria='Judge factual correctness against the expected output. Accept equivalent wording and accurate additional details; do not require customer IDs, optional caveats, or verbatim phrases. Fail material contradictions or unsupported claims.',evaluation_params=[LLMTestCaseParams.INPUT,LLMTestCaseParams.ACTUAL_OUTPUT,LLMTestCaseParams.EXPECTED_OUTPUT],model='gpt-4o-mini',threshold=0.8,async_mode=False)
        metric.measure(LLMTestCase(input=question,actual_output=answer,expected_output=reference))
        results.append({'id':id,'expected_pass':label,'judge_pass':metric.is_successful(),'score':metric.score,'reason':metric.reason})
    from pathlib import Path
    Path('evaluation/deepeval/results-calibration.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))

if __name__=='__main__': main()
