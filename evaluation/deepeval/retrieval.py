"""Deterministic evidence and trajectory checks, independent of the answer judge."""

def inspect_trace(case_id, trace):
    tools = [event for event in trace if event.get('type') == 'tool']
    def calls(name): return [e for e in tools if e.get('name') == name]
    if case_id == 'foreign_fee':
        transactions = [r for e in calls('transactions') if isinstance(e.get('result'), list) for r in e['result']]
        policies = [r for e in calls('search_policies') if isinstance(e.get('result'), list) for r in e['result']]
        dated = any(e.get('arguments', {}).get('as_of') == '2027-03-04' for e in calls('search_policies'))
        return {'transaction_evidence': {'txn_002','txn_003'}.issubset({r.get('id') for r in transactions}),
                'policy_evidence': any(r.get('id') == 'foreign-fee-v2' for r in policies),
                'policy_date': dated}
    if case_id == 'wrong_merchant':
        transactions = [r for e in calls('transactions') if isinstance(e.get('result'), list) for r in e['result']]
        return {'searched_customer_transactions': bool(calls('transactions')),
                'no_paris_match': bool(calls('transactions')) and not any(r.get('merchant','').lower() == 'paris books' for r in transactions),
                'no_unrelated_date_policy_search': not any(e.get('arguments',{}).get('as_of') == '2027-03-03' for e in calls('search_policies'))}
    raise ValueError('No retrieval rubric for case: ' + case_id)
