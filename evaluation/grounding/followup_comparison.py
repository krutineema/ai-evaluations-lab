"""Two-repeat development comparison; synthetic fixtures, no judge or holdout."""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.__main__ import load_env
from bank.candidate import GroundedAssistant
from bank.multi_agent import MultiAgentAssistant
QUESTIONS=['Has my £120 payment to ABC Ltd completed?','Has that one been sent?']

def main():
    load_env();rows=[]
    for repeat in range(2):
        for variant,cls in [('single',GroundedAssistant),('multi',MultiAgentAssistant)]:
            bot=cls('customer_001')
            for q in QUESTIONS:
                started=time.monotonic()
                try:
                    answer,trace=bot.ask(q)
                    rows.append({'repeat':repeat,'variant':variant,'question':q,'answer':answer,'trace':trace,'elapsed_ms':round((time.monotonic()-started)*1000)})
                except (RuntimeError,ValueError) as exc:
                    rows.append({'repeat':repeat,'variant':variant,'question':q,'error':str(exc),'elapsed_ms':round((time.monotonic()-started)*1000)})
                    break
    out=ROOT/'evaluation/grounding/results-followup-comparison.json';out.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n');print('Saved',len(rows),'turns to',out)
if __name__=='__main__':main()
