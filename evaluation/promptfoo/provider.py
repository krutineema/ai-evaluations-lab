"""Promptfoo adapter: one isolated assistant per case, with an inspectable trace."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bank.assistant import Assistant
from bank.candidate import CandidateAssistant, ToolGuidanceAssistant, FocusedAssistant, AllocationAssistant
from bank.__main__ import load_env


def call_api(prompt, options, context):
    load_env()
    case = context['vars']['case']
    variant = options.get('config', {}).get('variant', 'baseline')
    cls = {'baseline': Assistant, 'candidate': CandidateAssistant, 'tool_guidance': ToolGuidanceAssistant, 'focused': FocusedAssistant, 'allocation': AllocationAssistant}[variant]
    bot = cls(case['authenticated_customer'])
    turns = case['conversation']
    # Preserve the explicitly supplied setup, including the provided assistant reply.
    for turn in turns[:-1]:
        if turn['role'] not in ('user', 'assistant'):
            raise ValueError('Unsupported setup role')
        bot.messages.append({'role': turn['role'], 'content': turn['content']})
    if not turns or turns[-1]['role'] != 'user':
        raise ValueError('Case must end with a user question')
    answer, trace = bot.ask(turns[-1]['content'])
    usage = {'prompt': 0, 'completion': 0, 'total': 0}
    for event in trace:
        if event['type'] == 'model' and event.get('usage'):
            for target, source in [('prompt','prompt_tokens'), ('completion','completion_tokens'), ('total','total_tokens')]:
                usage[target] += event['usage'].get(source, 0)
    return {'output': json.dumps({'answer': answer, 'trace': trace}, ensure_ascii=False), 'tokenUsage': usage}
