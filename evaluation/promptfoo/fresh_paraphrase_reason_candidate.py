"""Candidate rubric: preserve unsupported-versus-contradicted distinction."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parent / 'fresh_paraphrase_review.py'
spec = importlib.util.spec_from_file_location('frozen_paraphrase_review', path)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def generate_tests(config=None):
    tests = base.generate_tests(config)
    for test in tests:
        test['assert'][0]['value'] += (
            '\nWhen explaining a rejection, distinguish a claim not established by the evidence '
            'from a claim contradicted by evidence. Do not call missing support a contradiction '
            'unless the evidence actually rules the claim out.'
        )
    return tests


def call_api(prompt, options, context):
    return base.call_api(prompt, options, context)
