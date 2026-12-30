"""Replay recorded outputs without making assistant API calls."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parent / 'results/baseline.json'

def call_api(prompt, options, context):
    target = context['vars']['case']['id']
    rows = json.loads(PATH.read_text())['results']['results']
    matches = [r for r in rows if r['testCase']['vars']['case']['id'] == target]
    if len(matches) != 1:
        raise ValueError('Expected exactly one saved baseline result for ' + target)
    return {'output': matches[0]['response']['output']}
