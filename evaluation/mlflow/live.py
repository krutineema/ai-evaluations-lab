"""Local MLflow instrumentation for actual assistant execution."""
import argparse
import json
import sys
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import mlflow
from bank.assistant import Assistant
from bank.candidate import GroundedAssistant
from bank.__main__ import load_env

class LiveTracingMixin:
    @contextmanager
    def instrument(self, name, inputs):
        with mlflow.start_span(name=name) as span:
            span.set_inputs(inputs)
            yield span

class TracedBaseline(LiveTracingMixin, Assistant): pass
class TracedCandidate(LiveTracingMixin, GroundedAssistant): pass

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--variant', choices=['baseline','candidate'],default='candidate')
    parser.add_argument('--customer', choices=['customer_001','customer_002','customer_003'],default='customer_001')
    parser.add_argument('--question', required=True)
    args=parser.parse_args()
    load_env()
    store=ROOT/'evaluation/mlflow/mlruns'
    mlflow.set_tracking_uri(store.as_uri())
    mlflow.set_experiment('northstar-live')
    cls=TracedCandidate if args.variant=='candidate' else TracedBaseline
    with mlflow.start_run(run_name=args.variant):
        mlflow.log_params({'variant':args.variant,'customer':args.customer,'fixture_version':'1.2'})
        with mlflow.start_span(name='assistant_turn') as root:
            root.set_inputs({'question':args.question,'customer':args.customer})
            answer,trace=cls(args.customer).ask(args.question)
            root.set_outputs({'answer':answer})
        mlflow.log_dict({'question':args.question,'answer':answer,'trace':trace},'trace.json')
        totals=[e['usage'] for e in trace if e.get('type')=='model' and e.get('usage')]
        mlflow.log_metrics({'total_tokens':sum(x.get('total_tokens',0) for x in totals), 'tool_calls':sum(e.get('type')=='tool' for e in trace)})
    print(answer)

if __name__=='__main__': main()
