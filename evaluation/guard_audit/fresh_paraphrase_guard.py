"""Record current pattern-guard decisions without reading human labels."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bank.response_guards import validate_writer_answer

cases = json.loads((Path(__file__).parent / 'fresh_paraphrase_review.json').read_text())
print(json.dumps([{'id': c['id'], 'rejection': validate_writer_answer(c['answer'], c['question'])}
                  for c in cases], indent=2))
