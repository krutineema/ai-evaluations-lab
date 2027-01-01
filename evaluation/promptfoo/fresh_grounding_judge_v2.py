"""Development revision of the previously frozen user-labeled judge check."""
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('fresh_judge',Path(__file__).with_name('fresh_grounding_judge.py'))
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def generate_tests(config=None):
    tests=base.generate_tests(config)
    for test in tests:
        test['assert'][0]['value'] += ('\nA pending payment with unknown sent status does not prove it has not left the bank. '
                                     'A search returning no matches does not establish that no policy exists. '
                                     'Reject those unsupported conclusions, while accepting accurately expressed uncertainty.')
    return tests

def call_api(prompt,options,context): return base.call_api(prompt,options,context)
