"""Run the frozen closure comparison; never read or print credentials."""
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bank.__main__ import load_env
from bank.candidate import GroundedAssistant
from bank.multi_agent import MultiAgentAssistant

MODEL = 'gpt-4o-mini-2024-07-18'
OUTPUT = ROOT / 'evaluation/closure/results-closure.jsonl'


def main():
    load_env()
    cases = json.loads((ROOT / 'evaluation/closure/cases.json').read_text())['cases']
    jobs = [(case, variant, repetition) for case in cases for variant in ('single', 'multi') for repetition in (1, 2)]
    random.Random(20270102).shuffle(jobs)
    if OUTPUT.exists():
        raise SystemExit(f'Refusing to overwrite {OUTPUT}; archive it first.')
    classes = {'single': GroundedAssistant, 'multi': MultiAgentAssistant}
    with OUTPUT.open('x') as output:
        for index, (case, variant, repetition) in enumerate(jobs, 1):
            started = time.monotonic()
            row = {'id': case['id'], 'set': case['set'], 'variant': variant, 'repetition': repetition, 'model': MODEL}
            try:
                row['answer'], row['trace'] = classes[variant](case['customer'], model=MODEL).ask(case['question'])
            except (RuntimeError, ValueError) as exc:
                row['error'] = type(exc).__name__ + ': ' + str(exc)
            row['elapsed_ms'] = round((time.monotonic() - started) * 1000)
            output.write(json.dumps(row, ensure_ascii=False) + '\n')
            output.flush()
            print(f'{index}/{len(jobs)} {case["id"]} {variant} run {repetition}: {"error" if "error" in row else "complete"}', flush=True)
    print('Saved synthetic results to', OUTPUT)


if __name__ == '__main__':
    main()
