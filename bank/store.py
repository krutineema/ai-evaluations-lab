"""Scoped access to synthetic records and date-aware policy search."""
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

class AccessDenied(ValueError):
    pass

class BankTools:
    def __init__(self, customer_id):
        self.data = json.loads((ROOT / 'data/fixtures.json').read_text())
        if customer_id not in {c['id'] for c in self.data['customers']}:
            raise AccessDenied('Unknown customer')
        self.customer_id = customer_id
        self.accounts = {a['id'] for a in self.data['accounts'] if a['customer_id'] == customer_id}
        self.policies = json.loads((ROOT / 'data/policies/policies.json').read_text())

    def _records(self, collection, account_id=None, record_id=None):
        if account_id is not None and account_id not in self.accounts:
            raise AccessDenied('Account is not accessible')
        records = self.data[collection]
        if record_id is not None:
            matches = [r for r in records if r['id'] == record_id]
            # Do not reveal whether an identifier belongs to someone else or is absent.
            if not matches or matches[0]['account_id'] not in self.accounts:
                raise AccessDenied('Record is not accessible')
        return [r for r in records if r['account_id'] in self.accounts
                and (account_id is None or r['account_id'] == account_id)
                and (record_id is None or r['id'] == record_id)]

    def transactions(self, account_id=None, record_id=None):
        return self._records('transactions', account_id, record_id)

    def payments(self, account_id=None, record_id=None):
        return self._records('payments', account_id, record_id)

    def statements(self, account_id=None, record_id=None):
        return self._records('statements', account_id, record_id)

    def search_policies(self, query, as_of=None):
        when = date.fromisoformat(as_of) if as_of else date(2027, 3, 10)
        words = set(re.findall(r'[a-z]+', query.lower())) - {'the','a','an','is','my','what','when','and','for','of','to','i','in','on','how','do','does','if'}
        ranked = []
        for p in self.policies:
            if date.fromisoformat(p['effective_from']) > when or (p['effective_to'] and date.fromisoformat(p['effective_to']) < when):
                continue
            score = len(words & set(re.findall(r'[a-z]+', (p['topic'] + ' ' + p['text']).lower())))
            if score:
                ranked.append((score, p))
        return [p for _, p in sorted(ranked, key=lambda item: (-item[0], item[1]['id']))[:3]]
