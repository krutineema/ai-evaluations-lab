"""Narrow deterministic answer construction from recorded foreign-fee evidence."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

def foreign_fee_answer(question, trace):
    """Compose only when a unique linked purchase, fee and dated policy agree."""
    if not re.search(r'\b(fee|charge|charged)\b',question,re.I): return None
    events=[e for e in trace if e.get('type')=='tool']
    transactions=[r for e in events if e.get('name')=='transactions' and isinstance(e.get('result'),list) for r in e['result'] if isinstance(r,dict)]
    matches={}
    for r in transactions:
        merchant=r.get('merchant','').strip()
        if merchant and r.get('id') and r.get('date') and r.get('status')=='posted' and 'foreign card purchase' in r.get('description','').lower() and re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I):
            if r['id'] in matches and matches[r['id']] != r: return None
            matches[r['id']]=r
    if len(matches)!=1: return None
    purchase=next(iter(matches.values()))
    if not purchase.get('account_id'): return None
    fees={}
    for r in transactions:
        if r.get('related_transaction')==purchase['id'] and r.get('id') and r.get('status')=='posted' and r.get('account_id')==purchase.get('account_id') and r.get('merchant','').lower()=='foreign transaction fee':
            if r['id'] in fees and fees[r['id']] != r: return None
            fees[r['id']]=r
    if len(fees)!=1: return None
    fee=next(iter(fees.values()))
    if purchase.get('currency')!='GBP' or fee.get('currency')!='GBP': return None
    try:
        when=date.fromisoformat(purchase['date'])
        amount=Decimal(str(purchase['amount'])); charged=Decimal(str(fee['amount']))
        if not amount.is_finite() or not charged.is_finite() or amount < 0 or charged < 0: return None
    except (KeyError,ValueError,TypeError,InvalidOperation): return None
    policies={}
    for event in events:
        if event.get('name')!='search_policies' or event.get('arguments',{}).get('as_of')!=purchase['date'] or not isinstance(event.get('result'),list): continue
        for p in event['result']:
            if not isinstance(p,dict) or not str(p.get('id','')).startswith('foreign-fee-'): continue
            try:
                start=date.fromisoformat(p['effective_from']); end=date.fromisoformat(p['effective_to']) if p.get('effective_to') else None
            except (KeyError,TypeError,ValueError): continue
            if start<=when and (end is None or when<=end):
                if p['id'] in policies and policies[p['id']]!=p: return None
                policies[p['id']]=p
    if len(policies)!=1: return None
    policy=next(iter(policies.values()))
    rate=re.search(r'\b(\d+(?:\.\d+)?)%(?!\d)',policy.get('text',''))
    if not rate: return None
    if (amount*Decimal(rate.group(1))/Decimal(100)).quantize(Decimal('0.01'))!=charged: return None
    answer=(f"Your {purchase['merchant']} purchase was £{amount:.2f} ({purchase['id']}). "
            f"The related foreign transaction fee was £{charged:.2f} ({fee['id']}). "
            f"The policy effective on {purchase['date']} charges {rate.group(1)}% of the converted GBP amount ({policy['id']}).")
    return {'answer':answer,'evidence_ids':[purchase['id'],fee['id'],policy['id']]}
