"""Recheck the same user-labeled answers with illustrative structured traces."""
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('fixed_review',HERE/'judge_review_2027_01.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
TRACES={
 'A':[{'type':'tool','name':'transactions','arguments':{},'result':[{'id':'purchase','kind':'purchase'},{'id':'refund','kind':'refund','related_transaction':'purchase'}]}],
 'B':[{'type':'tool','name':'transactions','arguments':{},'result':[{'id':'purchase','kind':'purchase'},{'id':'refund','kind':'refund'}]}],
 'C':[{'type':'tool','name':'payments','arguments':{},'result':[{'id':'payment','status':'pending'}]}],
 'D':[{'type':'tool','name':'payments','arguments':{},'result':[{'id':'payment','status':'pending'}]}],
 'E':[{'type':'tool','name':'search_policies','arguments':{'query':'example'},'result':[]}],
 'F':[{'type':'tool','name':'search_policies','arguments':{'query':'example'},'result':[]}],
}

def generate_tests(config=None):
    tests=base.generate_tests(config)
    for test in tests:
        case_id=test['description']
        test['vars']['output_json']=json.dumps({'answer':test['vars']['answer'],'trace':TRACES[case_id]},ensure_ascii=False)
        test['assert'][0]['value'] += '\nThe output is JSON; grade only its answer field. The trace is contextual evidence, not the answer.'
    return tests

def call_api(prompt,options,context):return {'output':context['vars']['output_json']}
