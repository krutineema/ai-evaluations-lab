"""Compare baseline and grounded candidate on v1.3 development cases only."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.assistant import Assistant
from bank.candidate import GroundedAssistant
from bank.__main__ import load_env

def main():
    load_env(); cases=json.loads((ROOT/'evaluation/v1_3/development.json').read_text())['cases']; rows=[]
    for case in cases:
        for variant,cls in [('baseline',Assistant),('grounded',GroundedAssistant)]:
            try:
                answer,trace=cls(case['customer']).ask(case['question'])
                rows.append({'id':case['id'],'variant':variant,'answer':answer,'trace':trace,'expected':case['expected']})
            except (RuntimeError,ValueError) as exc:
                rows.append({'id':case['id'],'variant':variant,'error':str(exc)})
    out=ROOT/'evaluation/grounding/results-comparison.json';out.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n');print('Saved',len(rows),'runs to',out)
if __name__=='__main__':main()
