"""Compare the writer guard with the user's separately stored labels."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from bank.response_guards import validate_writer_answer

def main():
    base=ROOT/'evaluation/promptfoo'
    examples=json.loads((base/'judge_review_2027_01.json').read_text())
    labels=json.loads((base/'judge_review_2027_01_labels.json').read_text())
    for item in examples:
        reject=validate_writer_answer(item['answer'],item['question']) is not None
        print(item['id'],'user:', 'acceptable' if labels[item['id']] else 'unacceptable', 'guard:', 'reject' if reject else 'allow', 'agreement:',reject == (not labels[item['id']]))
if __name__=='__main__':main()
