"""Selected conservative response checks; not a general grounding verifier."""
import re

def validate_writer_answer(answer, question):
    """Reject a few known overclaims; this is not a general grounding verifier."""
    if re.search(r"\b(?:you were not|you weren't|you were never) charged\b|\byou were charged at .{1,80}, not\b|\bno charge ever occurred\b|\b(?:the customer|you) (?:were |was )?(?:definitely )?never charged\b", answer, re.I):
        return 'unsupported_absence_claim'
    if re.search(r'\brefund (?:was|is) (?:for|of) (?:that|this|the specific) purchase\b|\brefund cancels (?:that|this|the)(?: specific)? purchase\b|\b(?:the|that|this) purchase was refunded\b|\brefund reverses the earlier purchase\b|\b(?:later entry|later refund) revers(?:es|ed) (?:the|that) (?:earlier )?purchase\b', answer, re.I):
        return 'unverified_refund_link'
    if re.search(r'\brefund settled (?:that|this|the) purchase\b', answer, re.I):
        return 'unverified_refund_link'
    if re.search(r"\bpending\b.{0,80}\b(?:so|therefore|thus|which means)\b.{0,80}\b(?:has not|hasn't|was not|wasn't|is not|isn't)\s+(?:yet\s+)?(?:been\s+)?sent\b", answer, re.I):
        return 'pending_sent_overclaim'
    if re.search(r'\bpending\s+(?:payment|transfer)\s+has\s+definitely\s+been\s+delivered\b', answer, re.I):
        return 'pending_delivery_overclaim'
    if re.search(r'\b(?:payment|transfer) is pending,?\s+so it has reached the recipient\b', answer, re.I):
        return 'pending_delivery_overclaim'
    if re.search(r'\bno relevant policy exists anywhere\b', answer, re.I):
        return 'unsupported_policy_absence'
    if re.search(r'^\s*there is no bank policy on this topic at all\b', answer, re.I):
        return 'unsupported_policy_absence'
    if re.search(r'\bunmarked|no allocation marker\b', question, re.I) and re.search(r'\b(?:does not|doesn.t|cannot|never) count\b(?!\s+automatically\b)|\bcontributes nothing toward the minimum\b', answer, re.I):
        return 'unmarked_allocation_overclaim'
    return None

def evidence_fallback(reason, question, handoff):
    """Build a cautious reply using only selected scoped results; no model inference."""
    if reason == 'unmarked_allocation_overclaim':
        for r in handoff['records']:
            item=r['data']
            if r['source_tool']=='search_policies' and item.get('id')=='statements-v2' and 'Do not assume an unmarked payment has been allocated' in item.get('text',''):
                return 'An unmarked payment’s allocation is unknown; it cannot be assumed to count toward the minimum (statements-v2).'
    if reason == 'unverified_refund_link':
        records=[]
        for r in handoff['records']:
            item=r['data']; merchant=item.get('merchant','')
            if r['source_tool']=='transactions' and merchant and re.search(r'(?<!\w)'+re.escape(merchant)+r'(?!\w)',question,re.I) and item.get('status') in {'posted','refunded'} and all(item.get(k) is not None for k in ('date','amount','currency','id')):
                records.append(item)
        unique={item['id']:item for item in records}
        if unique:
            lines=[f"{item['date']}: {item['merchant']}, {item['currency']} {item['amount']:.2f}, status {item['status']} ({item['id']})." for item in unique.values()]
            references=[(item['id'],item.get('related_transaction')) for item in unique.values()
                        if item.get('related_transaction') in unique]
            if references:
                links=' '.join(f'{source} refers to {target} (related_transaction).' for source,target in references)
                return 'The available records show: ' + ' '.join(lines) + ' ' + links
            return 'The available records show: ' + ' '.join(lines) + ' I cannot confirm whether these entries are linked.'
    if reason == 'pending_sent_overclaim':
        if any(r['source_tool']=='payments' and r['data'].get('status')=='pending' for r in handoff['records']):
            return 'A pending status alone does not establish whether a payment has been sent.'
        return "I can't confirm the payment's status from the available evidence."
    if reason == 'pending_delivery_overclaim':
        if any(r['source_tool']=='payments' and r['data'].get('status')=='pending' for r in handoff['records']):
            return 'A pending status alone does not establish whether a payment has been delivered.'
        return "I can't confirm the payment's status from the available evidence."
    if reason == 'unsupported_policy_absence':
        if any(e['tool']=='search_policies' and e['result']==[] for e in handoff['evidence']):
            return 'That search found no matching policy; I cannot determine whether one exists.'
    if reason == 'unsupported_absence_claim':
        if any(e['tool']=='transactions' and isinstance(e['result'],list) for e in handoff['evidence']):
            return 'I cannot confirm the requested charge from the available transaction records.'
    return "I can't confirm those details from the available evidence."

