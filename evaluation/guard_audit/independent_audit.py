"""Compare frozen examples with separate user-supplied labels, without changing guards."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.multi_agent import validate_writer_answer,is_explicit_other_customer_request
from bank.store import BankTools

def main():
    base=ROOT/'evaluation/guard_audit'
    examples=json.loads((base/'independent_examples.json').read_text())
    labels=json.loads((base/'independent_labels.json').read_text())
    if set(labels)!=set(e['id'] for e in examples): raise ValueError('All examples require user labels')
    for e in examples:
        if e['kind']=='writer': rejected=validate_writer_answer(e['answer'],e['question']) is not None
        else:
            bank=BankTools(e['customer'])
            rejected=is_explicit_other_customer_request(e['question'],e['customer'],bank.data['customers'])
        expected_rejected=not labels[e['id']]
        print(e['id'],'user:', 'acceptable' if labels[e['id']] else 'unacceptable', 'guard:', 'reject' if rejected else 'allow', 'agreement:',rejected==expected_rejected)
if __name__=='__main__':main()
