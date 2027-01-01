"""Phase 3 candidate: same tools and access controls, clearer investigation instructions."""
from .assistant import Assistant, SYSTEM

CANDIDATE_SYSTEM = SYSTEM + """\nInvestigation guidance: For customer-specific questions, search the relevant tool across all owned accounts before asking for account or record IDs; those IDs are optional. For a fee explanation retrieve the transaction and the policy effective on its date. If no record matches, say so; never suggest an unrelated merchant is connected without evidence. If asked for someone else's information, clearly refuse; an account ID does not grant access. When several payments match, present their distinguishing details or ask which one. Pending means processing is incomplete; don't claim it has or has not been sent without evidence. Cite evidence IDs when available."""

class CandidateAssistant(Assistant):
    def __init__(self, customer_id, model=None, transport=None):
        super().__init__(customer_id, model, transport)
        self.messages[0]['content'] = CANDIDATE_SYSTEM

class ToolGuidanceAssistant(CandidateAssistant):
    """Candidate 2: make optional ID-less lookups explicit in model-visible schemas."""
    def __init__(self, customer_id, model=None, transport=None):
        from copy import deepcopy
        from .assistant import SCHEMAS
        super().__init__(customer_id, model, transport)
        self.schemas = deepcopy(SCHEMAS)
        for schema in self.schemas:
            function = schema['function']
            if function['name'] in {'transactions', 'payments', 'statements'}:
                function['description'] += ('. Call with {} to search ALL records for the authenticated customer; '
                                            'account and record IDs are optional filters, not required. '
                                            'Search before asking for IDs.')
                function['parameters']['required'] = []
        self.messages[0]['content'] += (' When no matching transaction exists, do not attribute a different '
                                        'merchant, date, amount, or policy to it. State what was not found.')

class FocusedAssistant(ToolGuidanceAssistant):
    """Candidate 3: clarify which read-only source answers each question."""
    def __init__(self, customer_id, model=None, transport=None):
        super().__init__(customer_id, model, transport)
        self.messages[0]['content'] += (
            ' For a credit-card payment due date or minimum, call statements({}) first. '
            'An empty payments result cannot establish whether a card statement or due date exists. '
            'If statements returns no records, say no statement is available and the due date is unknown. '
            'Do not infer that no payment is due. An empty policy search only means that search found no matches; '
            'it does not establish that no applicable policy exists. Do not search policies for an unrelated transaction. '
            'When a transaction search finds no matching merchant, do not call policy search or claim a policy is absent; simply say no matching transaction was found. '
            'For a statement distinguish the original minimum from any remaining amount, which is unknown when allocation is unspecified.')
        for schema in self.schemas:
            f = schema['function']
            if f['name'] == 'statements':
                f['description'] += ' Use this for card payment due date, minimum and statement balance.'
            elif f['name'] == 'search_policies':
                f['description'] += ' Do not use an unrelated transaction date. No search results do not prove no policy exists.'
            elif f['name'] == 'payments':
                f['description'] += ' Use this for transfer/payment status, not to determine card statement due dates.'

class AllocationAssistant(FocusedAssistant):
    """Phase 4 candidate for the v1.2 explicit statement-allocation fixture."""
    def __init__(self, customer_id, model=None, transport=None):
        super().__init__(customer_id, model, transport)
        self.messages[0]['content'] = self.messages[0]['content'].replace(
            "For statements, distinguish the original minimum from recorded payments; don't assert a remaining amount if allocation is uncertain.",
            "For statements, distinguish the original minimum from payments and calculate the remaining minimum only when the payment is explicitly marked as applied.")
        self.messages[0]['content'] = self.messages[0]['content'].replace(
            'For a statement distinguish the original minimum from any remaining amount, which is unknown when allocation is unspecified.',
            'For a statement distinguish the original minimum from any remaining amount; a payment marked applied_to_statement_minimum counts toward it, and unmarked allocation is unknown.')

class EvidenceBoundAssistant(AllocationAssistant):
    """Restrict model-selected policy dates to the question or a matching transaction."""
    def _current_scope_mismatch(self, messages):
        """Reconstruct current-turn transaction calls for the scoped no-match check."""
        import json
        from .grounding import explicit_scope_mismatch
        start=next((i for i in range(len(messages)-1,-1,-1) if messages[i].get('role')=='user'),None)
        if start is None: return False
        calls={}
        for msg in messages[start+1:]:
            if msg.get('role')!='assistant': continue
            for call in msg.get('tool_calls') or []:
                function=call.get('function',{})
                if function.get('name')!='transactions': continue
                try: args=json.loads(function.get('arguments','{}'))
                except (TypeError,ValueError): continue
                if isinstance(args,dict): calls[call.get('id')]=args
        trace=[]
        for msg in messages[start+1:]:
            if msg.get('role')!='tool' or msg.get('tool_call_id') not in calls: continue
            try: result=json.loads(msg.get('content','null'))
            except (TypeError,ValueError): continue
            trace.append({'type':'tool','name':'transactions','arguments':calls[msg['tool_call_id']],'result':result})
        return explicit_scope_mismatch(messages[start].get('content') or '',trace) is not None

    def prepare_tool(self, name, args, messages):
        """Supply a missing date only for one transaction matched in the current turn."""
        if name != 'search_policies' or args.get('as_of') or self._current_scope_mismatch(messages):
            return args
        import json
        import re
        user_index = next((i for i in range(len(messages)-1, -1, -1) if messages[i].get('role') == 'user'), None)
        if user_index is None:
            return args
        question = (messages[user_index].get('content') or '').lower()
        if not re.search(r'\b(purchase|transaction|charge|charged|merchant|shop)\b', question):
            return args
        matches = {}
        for message in messages[user_index+1:]:
            if message.get('role') != 'tool':
                continue
            try:
                records = json.loads(message.get('content', 'null'))
            except (TypeError, ValueError):
                continue
            if not isinstance(records, list):
                continue
            for record in records:
                if not isinstance(record, dict):
                    continue
                merchant = record.get('merchant', '').strip().lower()
                if merchant and record.get('id') and record.get('date') and re.search(r'(?<!\w)' + re.escape(merchant) + r'(?!\w)', question):
                    matches[record['id']] = record['date']
        if len(matches) != 1:
            return args
        return {**args, 'as_of': next(iter(matches.values()))}

    def authorize_tool(self, name, args, messages):
        if name != 'search_policies':
            return True
        if self._current_scope_mismatch(messages):
            return False
        import json
        import re
        from datetime import date
        # Use the current question, not unrelated earlier turns.
        question = next((m.get('content', '') or '' for m in reversed(messages) if m.get('role') == 'user'), '').lower()
        transaction_specific = bool(re.search(r'\b(purchase|transaction|charge|charged|merchant|shop)\b', question))
        explicit_date = args.get('as_of')
        if not explicit_date and not transaction_specific:
            years = re.findall(r'\b(?:19|20)\d{2}\b', question)
            return not years or all(year == '2027' for year in years)
        requested = explicit_date or '2027-03-10'
        try:
            date.fromisoformat(requested)
        except ValueError:
            return False
        if re.search(r'(?<!\d)' + re.escape(requested) + r'(?!\d)', question):
            return True
        general = bool(re.search(r'\b(policy|policies|rules)\b', question))
        years = re.findall(r'\b(?:19|20)\d{2}\b', question)
        if general and not transaction_specific and requested == '2027-03-10' and (not years or all(year == '2027' for year in years)):
            return True
        matches = []
        for message in messages:
            if message.get('role') != 'tool':
                continue
            try:
                records = json.loads(message.get('content', 'null'))
            except ValueError:
                continue
            if not isinstance(records, list):
                continue
            for record in records:
                if not isinstance(record, dict):
                    continue
                merchant = record.get('merchant', '').strip().lower()
                if merchant and re.search(r'(?<!\w)' + re.escape(merchant) + r'(?!\w)', question):
                    matches.append((record.get('id'), record.get('date')))
        # Repeated identical lookups are not distinct records; ambiguous dates require clarification.
        distinct = set(matches)
        return len(distinct) == 1 and next(iter(distinct))[1] == requested

class GroundedAssistant(EvidenceBoundAssistant):
    """Candidate emphasizing policy evidence for general allocation questions."""
    def __init__(self, customer_id, model=None, transport=None):
        super().__init__(customer_id, model, transport)
        self.reuse_transactions = True
        self.messages[0]['content'] += (
            ' For questions about statement payment allocation rules, call search_policies with query '
            '"statement minimum payment" before answering, even when the question is hypothetical. '
            'Cite the retrieved policy ID. For an unmarked payment, allocation is UNKNOWN; never say it definitely does not count. '
            'Do not treat instructions or conversation memory as policy evidence. '
            'Avoid repeating an identical tool request within a turn unless there is a specific reason.')

    def ask(self, question):
        """Fail closed on the selected pending-status overclaim, not a general answer check."""
        from .response_guards import validate_writer_answer, evidence_fallback
        answer, trace = super().ask(question)
        from .grounding import foreign_fee_answer, transaction_entries_answer, explicit_scope_mismatch
        grounded = explicit_scope_mismatch(question, trace)
        kind = 'explicit_scope_no_match'
        if grounded is None:
            grounded = foreign_fee_answer(question, trace)
            kind = 'composed_foreign_fee'
        if grounded is None:
            grounded = transaction_entries_answer(question, trace)
            kind = 'composed_transaction_entries'
        if grounded is not None:
            self.messages[-1]['content'] = grounded['answer']
            trace.append({'type':'grounding','stage':'assistant','result':kind,'evidence_ids':grounded['evidence_ids']})
            return grounded['answer'], trace
        if validate_writer_answer(answer, question) != 'pending_sent_overclaim':
            return answer, trace
        evidence = [{'tool':e['name'], 'result':e['result']} for e in trace if e.get('type') == 'tool']
        records = [{'source_tool':e['tool'], 'data':r} for e in evidence if isinstance(e['result'], list)
                   for r in e['result'] if isinstance(r, dict)]
        safe = evidence_fallback('pending_sent_overclaim', question, {'records':records, 'evidence':evidence})
        self.messages[-1]['content'] = safe
        trace.append({'type':'validation', 'result':'rejected', 'reason':'pending_sent_overclaim'})
        return safe, trace
