"""Narrow deterministic answer construction from recorded foreign-fee evidence."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation


def _question_pound_amounts(question):
    """Return explicitly written GBP amounts, or None for unsupported syntax."""
    pattern=r'£\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?(?![\d,.])'
    matches=list(re.finditer(pattern,question))
    if len(matches)!=question.count('£'): return None
    try:
        return [Decimal(m.group(1).replace(',','') + ('.'+m.group(2) if m.group(2) else '')) for m in matches]
    except InvalidOperation:
        return None

def _question_date_matches(question, when):
    """Conservatively reject explicit dates that do not name the purchase date."""
    if re.search(r'\b\d{1,4}/\d{1,2}/\d{1,4}\b',question): return False
    years=re.findall(r'\b(?:19|20)\d{2}\b',question)
    if any(int(year)!=when.year for year in years): return False
    for text in re.findall(r'\b\d{4}-\d{2}-\d{2}\b',question):
        try:
            if date.fromisoformat(text)!=when: return False
        except ValueError: return False
    months={'january':1,'february':2,'march':3,'april':4,'may':5,'june':6,'july':7,'august':8,'september':9,'october':10,'november':11,'december':12}
    names='|'.join(months)
    for m in re.finditer(r'\b('+names+r')\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b',question,re.I):
        if months[m.group(1).lower()]!=when.month or int(m.group(2))!=when.day or (m.group(3) and int(m.group(3))!=when.year): return False
    for m in re.finditer(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+('+names+r')(?:,?\s+(\d{4}))?\b',question,re.I):
        if int(m.group(1))!=when.day or months[m.group(2).lower()]!=when.month or (m.group(3) and int(m.group(3))!=when.year): return False
    return True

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
    amounts=_question_pound_amounts(question)
    if amounts is None or any(value not in {amount,charged} for value in amounts) or not _question_date_matches(question,when): return None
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


def transaction_entries_answer(question, trace):
    """List multiple matching synthetic transactions without guessing relationships."""
    if not re.search(r'\b(items|entries|transactions|purchases|charges)\b', question, re.I): return None
    # Avoid broadening a request for a single date, item or status.
    if re.search(r'\b(first|last|latest|only|refund|refunded|march|january|february|april|may|june|july|august|september|october|november|december)\b|\b\d{4}-\d{2}-\d{2}\b',question,re.I): return None
    events=[e for e in trace if e.get('type')=='tool' and e.get('name')=='transactions' and e.get('arguments')=={} and isinstance(e.get('result'),list)]
    if not events: return None
    # Multiple complete searches must agree; conflicting snapshots should not be combined.
    import json
    try:
        snapshots=[json.dumps(e['result'],sort_keys=True,ensure_ascii=False) for e in events]
    except (TypeError,ValueError): return None
    if len(set(snapshots))!=1: return None
    matched={}
    for r in events[0]['result']:
        if not isinstance(r,dict): continue
        merchant=r.get('merchant','').strip()
        if not merchant or not re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I): continue
        if not r.get('id') or not r.get('account_id') or not r.get('date'): return None
        if r['id'] in matched and matched[r['id']]!=r: return None
        matched[r['id']]=r
    amounts=_question_pound_amounts(question)
    if amounts is None or len(set(amounts))>1: return None
    if amounts:
        try:
            target=amounts[0]
            matched={key:r for key,r in matched.items() if Decimal(str(r.get('amount'))) == target}
        except (InvalidOperation,ValueError,TypeError): return None
    if len(matched)<2 or len({r['merchant'].casefold() for r in matched.values()})!=1: return None
    if len({r['account_id'] for r in matched.values()})!=1: return None
    lines=[]
    for r in sorted(matched.values(),key=lambda item:(item['date'],item['id'])):
        description=r.get('description','').lower()
        kind='purchase' if r.get('status')=='posted' and description=='card purchase' else 'refund' if r.get('status')=='refunded' and description=='refund of purchase' else None
        if kind is None or r.get('currency')!='GBP': return None
        try:
            date.fromisoformat(r['date']);amount=Decimal(str(r['amount']))
            if not amount.is_finite() or amount<0: return None
            lines.append(f"{r['date']}: {kind} for £{amount:.2f} ({r['id']}).")
        except (KeyError,TypeError,ValueError,InvalidOperation): return None
    links=[(r['id'],r.get('related_transaction')) for r in matched.values() if r.get('related_transaction') in matched]
    note=' '.join(f'{source} refers to {target} (related_transaction).' for source,target in links) if links else 'I cannot confirm whether these entries are linked.'
    return {'answer':'The available records show: '+' '.join(lines)+' '+note,'evidence_ids':list(matched)}


def explicit_scope_mismatch(question, trace):
    """Report a narrow no-match only after a complete customer-scoped lookup."""
    import json
    if re.search(r'\b(roughly|around|approximately|near|between|before|after|since|until)\b',question,re.I): return None
    if re.search(r'\b\d{1,4}/\d{1,2}/\d{1,4}\b',question): return None
    iso_dates=re.findall(r'\b\d{4}-\d{2}-\d{2}\b',question)
    month_names='january|february|march|april|may|june|july|august|september|october|november|december'
    named_dates=re.findall(r'\b(?:'+month_names+r')\s+\d{1,2}(?:st|nd|rd|th)?\b|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:'+month_names+r')\b',question,re.I)
    years=re.findall(r'\b(?:19|20)\d{2}\b',question)
    if len(iso_dates)+len(named_dates)>1 or len(set(years))>1: return None
    amounts=_question_pound_amounts(question)
    if amounts is None: return None
    has_date=bool(re.search(r'\b(?:19|20)\d{2}\b|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b',question,re.I))
    if not amounts and not has_date: return None
    events=[e for e in trace if e.get('type')=='tool' and e.get('name')=='transactions' and e.get('arguments')=={} and isinstance(e.get('result'),list)]
    if not events: return None
    try:
        if len({json.dumps(e['result'],sort_keys=True,ensure_ascii=False) for e in events})!=1: return None
    except (TypeError,ValueError): return None
    records=[r for r in events[0]['result'] if isinstance(r,dict)]
    matches={}
    for r in records:
        merchant=r.get('merchant','').strip()
        if merchant and r.get('id') and re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I):
            if r['id'] in matches and matches[r['id']]!=r: return None
            matches[r['id']]=r
    if not matches or len({r['merchant'].casefold() for r in matches.values()})!=1: return None
    if any(not r.get('account_id') for r in matches.values()) or len({r['account_id'] for r in matches.values()})!=1: return None
    related=[r for r in records if r.get('related_transaction') in matches and r.get('account_id') in {x['account_id'] for x in matches.values()}]
    candidates=list(matches.values())+related
    try:
        if any(not r.get('id') or not r.get('date') for r in candidates): return None
        if amounts and any(r.get('currency')!='GBP' for r in candidates): return None
        values=[Decimal(str(r['amount'])) for r in candidates] if amounts else []
        if any(not value.is_finite() for value in values): return None
        dates=[date.fromisoformat(r['date']) for r in candidates]
    except (KeyError,ValueError,TypeError,InvalidOperation): return None
    # A single amount and date must agree on at least one record. For several
    # amounts, accept separate explicitly related records; ambiguity abstains.
    amount_ok=not amounts or all(a in values for a in amounts)
    date_ok=not has_date or any(_question_date_matches(question,d) for d in dates)
    if len(amounts)==1 and has_date:
        matching=any(value==amounts[0] and _question_date_matches(question,d) for value,d in zip(values,dates))
    else:
        matching=amount_ok and date_ok
    if matching: return None
    merchant=next(iter(matches.values()))['merchant']
    return {'answer':f'I could not find a {merchant} transaction matching the stated amount or date in the available records. Please check those details.',
            'evidence_ids':list(matches)}
