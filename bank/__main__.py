import argparse
import json
import os
from pathlib import Path
from .assistant import Assistant
from .store import AccessDenied

def load_env():
    path = Path('.env')
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                if key.strip() in {'OPENAI_API_KEY','OPENAI_MODEL'}:
                    os.environ.setdefault(key.strip(), value.strip().strip('"\''))

def main():
    parser = argparse.ArgumentParser(description='Fictional Northstar Bank assistant')
    parser.add_argument('--customer', default='customer_001', choices=['customer_001','customer_002','customer_003'], help='Simulated identity; not real authentication')
    parser.add_argument('--trace', action='store_true', help='Print synthetic tool results and usage after each turn')
    args = parser.parse_args()
    load_env()
    bot = Assistant(args.customer)
    print(f'Northstar Bank simulation ({args.customer}). Type /quit to exit.')
    while True:
        try:
            question = input('\nYou: ').strip()
            if question.lower() in {'/quit','/exit'}:
                break
            answer, trace = bot.ask(question)
            print('\nAssistant:', answer)
            if args.trace:
                print('\nTrace:', json.dumps(trace, indent=2, ensure_ascii=False))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except (RuntimeError, ValueError, AccessDenied) as exc:
            print(f'Error: {exc}')

if __name__ == '__main__':
    main()
