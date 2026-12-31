"""Frozen five-case holdout replay: baseline and v1.2 candidate; local JSON only."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from bank.__main__ import load_env
from bank.assistant import Assistant
from bank.candidate import AllocationAssistant

DATA=ROOT/'evaluation/v1/holdout.json'
OUT=ROOT/'evaluation/deepeval/results-holdout.json'

def main():
    load_env()
    cases=json.loads(DATA.read_text())['cases']
    rows=[]
    for case in cases:
        for name,cls in [('baseline',Assistant),('allocation_candidate',AllocationAssistant)]:
            bot=cls(case['authenticated_customer'])
            try:
                answer,trace=bot.ask(case['conversation'][-1]['content'])
                rows.append({'id':case['id'],'variant':name,'answer':answer,'trace':trace})
            except Exception as exc:
                rows.append({'id':case['id'],'variant':name,'error':type(exc).__name__})
    result={'dataset_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest(),'case_version':'1.0','fixture_version':'1.2','rows':rows}
    OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print('Wrote',len(rows),'runs to',OUT)

if __name__=='__main__': main()
