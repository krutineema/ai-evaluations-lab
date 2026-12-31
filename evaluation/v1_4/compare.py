import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.__main__ import load_env
from bank.candidate import GroundedAssistant
from bank.multi_agent import MultiAgentAssistant

def main():
    load_env();cases=json.loads((ROOT/'evaluation/v1_4/development.json').read_text())['cases'];rows=[]
    for case in cases:
        for variant,cls in [('single',GroundedAssistant),('multi',MultiAgentAssistant)]:
            started=time.monotonic()
            try:
                answer,trace=cls(case['customer']).ask(case['question'])
                rows.append({'id':case['id'],'variant':variant,'answer':answer,'trace':trace,'elapsed_ms':round((time.monotonic()-started)*1000)})
            except (ValueError,RuntimeError) as exc:rows.append({'id':case['id'],'variant':variant,'error':str(exc),'elapsed_ms':round((time.monotonic()-started)*1000)})
    out=ROOT/'evaluation/v1_4/results-comparison.json';out.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n');print('Saved',len(rows),'runs to',out)
if __name__=='__main__':main()
