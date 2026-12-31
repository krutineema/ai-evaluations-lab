"""Import synthetic saved traces into a local MLflow run; span times are replay times."""
import json
from pathlib import Path
import mlflow

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'evaluation/deepeval/results-holdout.json'
STORE=ROOT/'evaluation/mlflow/mlruns'

def main():
    mlflow.set_tracking_uri(STORE.as_uri())
    mlflow.set_experiment('northstar-holdout-replay')
    data=json.loads(SOURCE.read_text())
    for row in data['rows']:
        if 'error' in row: continue
        with mlflow.start_run(run_name=row['variant']+'-'+row['id']):
            mlflow.log_params({'case_id':row['id'],'variant':row['variant'],'source':'saved-holdout-replay','fixture_version':'1.2'})
            with mlflow.start_span(name='saved_conversation') as root:
                root.set_inputs({'case_id':row['id']})
                for event in row['trace']:
                    with mlflow.start_span(name=event.get('name',event['type'])) as child:
                        child.set_inputs(event.get('arguments',{}))
                        child.set_outputs(event.get('result',event.get('usage',{})))
                        child.set_attribute('original_duration_ms',event.get('duration_ms',0))
                root.set_outputs({'answer':row['answer']})
            mlflow.log_dict({'answer':row['answer'],'trace':row['trace']},'original_trace.json')
    print('Imported',len(data['rows']),'saved rows to',STORE)

if __name__=='__main__': main()
