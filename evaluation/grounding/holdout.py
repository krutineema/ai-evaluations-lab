"""Run the frozen v1.3 holdout once per variant."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.assistant import Assistant
from bank.candidate import GroundedAssistant
from bank.__main__ import load_env

def main():
    load_env();cases=json.loads((ROOT/'evaluation/v1_3/holdout.json').read_text())['cases'];rows=[]
    for case in cases:
        for name,cls in [('baseline',Assistant),('grounded',GroundedAssistant)]:
            try:
                answer,trace=cls(case['customer']).ask(case['question'])
                rows.append({'id':case['id'],'variant':name,'answer':answer,'trace':trace,'expected':case['expected']})
            except (ValueError,RuntimeError) as exc: rows.append({'id':case['id'],'variant':name,'error':str(exc)})
    out=ROOT/'evaluation/grounding/results-holdout.json';out.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n');print('Saved',len(rows),'runs to',out)
if __name__=='__main__':main()
