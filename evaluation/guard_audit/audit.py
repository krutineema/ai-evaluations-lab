"""Proposed guard labels; deliberately report mistakes instead of hiding them."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.multi_agent import validate_writer_answer

def main():
 rows=json.loads((ROOT/'evaluation/guard_audit/examples.json').read_text())
 for r in rows:
  reason=validate_writer_answer(r['answer'],r['question']); actual=bool(reason)
  print(r['id'], 'MATCH' if actual==r['should_reject'] else 'DISAGREEMENT', 'expected_reject=',r['should_reject'],'reason=',reason)
if __name__=='__main__': main()
