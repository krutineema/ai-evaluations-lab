"""Run only v1.3 development cases; holdout is never loaded."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from bank.__main__ import load_env
from bank.candidate import EvidenceBoundAssistant

def main():
    load_env()
    data=json.loads((ROOT/'evaluation/v1_3/development.json').read_text())
    results=[]
    for case in data['cases']:
        try:
            answer,trace=EvidenceBoundAssistant(case['customer']).ask(case['question'])
            results.append({'id':case['id'],'answer':answer,'trace':trace,'expected':case['expected']})
        except (ValueError,RuntimeError) as error:
            results.append({'id':case['id'],'error':str(error)})
    out=ROOT/'evaluation/v1_3/results-development.json'
    out.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    print('Wrote',len(results),'cases to',out)
if __name__=='__main__': main()
