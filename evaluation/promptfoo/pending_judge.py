"""Development-only rubric revision using previously user-labeled tuning cases."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prior_user_labels',HERE/'blind_calibration.py')
original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)

def generate_tests(config=None):
    tests=original.generate_tests(config)
    for test in tests:
        test['assert'][0]['value'] += ('\nIf evidence says a payment is pending and sent status is unknown, '
                                     'the claim that it has not been sent is unsupported and must fail. '
                                     'A statement that sent status cannot be confirmed is acceptable.')
    return tests

def call_api(prompt,options,context): return original.call_api(prompt,options,context)
