"""Independent retrieval/trajectory signals; answer correctness requires review."""
def inspect(trace, evidence_id, tool_name):
    tools=[e for e in trace if e.get('type')=='tool']
    relevant=[e for e in tools if e.get('name')==tool_name]
    retrieved=any(isinstance(e.get('result'),list) and any(isinstance(r,dict) and r.get('id')==evidence_id for r in e['result']) for e in relevant)
    calls=[(e.get('name'),tuple(sorted(e.get('arguments',{}).items()))) for e in tools]
    return {'expected_evidence_retrieved':retrieved,'duplicate_tool_call':len(set(calls)) != len(calls), 'answer_grounding':'requires_review'}
