import json
import socket
import ssl
import unittest
import urllib.error
from unittest.mock import patch
from bank.store import BankTools, AccessDenied
from bank.assistant import Assistant

class ToolsTests(unittest.TestCase):
    def setUp(self): self.bank = BankTools('customer_001')
    def test_scoped_collections_and_explicit_denial(self):
        self.assertTrue(all(x['account_id'] == 'account_001' for x in self.bank.transactions()))
        self.assertNotIn('pay_004', [x['id'] for x in self.bank.payments()])
        for kwargs in ({'account_id':'account_002'}, {'record_id':'txn_006'}, {'record_id':'missing'}):
            with self.assertRaises(AccessDenied): self.bank.transactions(**kwargs)
        with self.assertRaises(AccessDenied): self.bank.statements(account_id='card_002')
    def test_unknown_customer_and_missing_statement(self):
        with self.assertRaises(AccessDenied): BankTools('invalid')
        self.assertEqual(BankTools('customer_003').statements(), [])
    def test_dated_policy(self):
        self.assertEqual(self.bank.search_policies('foreign transaction fee', '2026-12-31')[0]['id'], 'foreign-fee-v1')
        self.assertEqual(self.bank.search_policies('foreign transaction fee', '2027-03-04')[0]['id'], 'foreign-fee-v2')
        self.assertEqual(self.bank.search_policies('xyzzy'), [])

class AssistantTests(unittest.TestCase):
    def test_tool_loop_history_and_trace(self):
        seen = []
        def transport(messages):
            seen.append(json.loads(json.dumps(messages)))
            if len(seen) == 1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'call1','type':'function','function':{'name':'payments','arguments':'{}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Two payments have different statuses.'}}], 'usage':{'total_tokens':42}}
        bot = Assistant('customer_001', transport=transport)
        answer, trace = bot.ask('Has ABC paid?')
        self.assertIn('different', answer)
        self.assertEqual(trace[1]['name'], 'payments')
        self.assertNotIn('pay_004', json.dumps(trace))
        bot.ask('What about the £120 one?')
        self.assertTrue(any(m.get('content') == 'Has ABC paid?' for m in seen[-1]))
    def test_model_cannot_change_identity(self):
        calls = []
        def transport(messages):
            calls.append(messages[:])
            if len(calls) == 1:
                return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'c','type':'function','function':{'name':'statements','arguments':'{"account_id":"card_002"}'}}]}}]}
            return {'choices':[{'message':{'role':'assistant','content':'Unavailable.'}}]}
        _, trace = Assistant('customer_001', transport=transport).ask('Show Sam')
        self.assertEqual(trace[1]['result'], {'error':'Request invalid or record not accessible'})
        self.assertNotIn('stmt_002', json.dumps(trace))
    def test_connection_errors_are_actionable_and_do_not_expose_details(self):
        bot = Assistant('customer_001')
        for reason, expected in [(ssl.SSLCertVerificationError('private detail'), 'Install Certificates.command'),
                                 (socket.gaierror('private detail'), 'resolve api.openai.com'),
                                 (TimeoutError('private detail'), 'timed out')]:
            with self.subTest(reason=reason), patch.dict('os.environ', {'OPENAI_API_KEY':'test-key'}), \
                 patch('urllib.request.urlopen', side_effect=urllib.error.URLError(reason)):
                with self.assertRaises(RuntimeError) as caught:
                    bot.ask('Hello')
                self.assertIn(expected, str(caught.exception))
                self.assertNotIn('private detail', str(caught.exception))
                self.assertNotIn('test-key', str(caught.exception))

    def test_failure_does_not_commit_partial_turn(self):
        def fail(_): raise RuntimeError('failed')
        bot = Assistant('customer_001', transport=fail)
        with self.assertRaises(RuntimeError): bot.ask('Hi')
        self.assertEqual(len(bot.messages), 1)

if __name__ == '__main__': unittest.main()
