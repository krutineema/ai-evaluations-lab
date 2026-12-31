"""Compare experimental multi-agent answers to saved single-agent development results."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.multi_agent import MultiAgentAssistant
from bank.__main__ import load_env

def main():
    load_env();cases=json.loads((ROOT/'evaluation/v1_3/development.json').read_text())['cases'];rows=[]
    for c in cases:
        try:
            answer,trace=MultiAgentAssistant(c['customer']).ask(c['question'])
            rows.append({'id':c['id'],'answer':answer,'trace':trace,'expected':c['expected']})
        except (RuntimeError,ValueError) as exc:rows.append({'id':c['id'],'error':str(exc)})
    out=ROOT/'evaluation/grounding/results-multiagent.json';out.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n');print('Saved',len(rows),'runs to',out)
if __name__=='__main__':main()
