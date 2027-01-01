import json
import unittest
from unittest.mock import patch
from bank.candidate import GroundedAssistant


def scripted_turns(arguments):
    """Generate one tool request per response, then an answer; repeat per turn."""
    state={'index':0}
    def transport(_):
        i=state['index'];state['index']+=1
        if i % (len(arguments)+1)==len(arguments):
            return {'choices':[{'message':{'role':'assistant','content':'Done'}}]}
        return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':str(i),'type':'function','function':{'name':'transactions','arguments':json.dumps(arguments[i % (len(arguments)+1)])}}]}}]}
    return transport

class TransactionReuseTests(unittest.TestCase):
    def test_duplicate_is_reused_only_within_the_same_turn(self):
        bot=GroundedAssistant('customer_001',transport=scripted_turns([{},{}]))
        with patch.object(bot.tools,'transactions',wraps=bot.tools.transactions) as lookup:
            _,first=bot.ask('Show my transactions.')
            self.assertEqual(lookup.call_count,1)
            _,second=bot.ask('Show them again.')
            self.assertEqual(lookup.call_count,2)
        for trace in [first,second]:
            events=[e for e in trace if e.get('name')=='transactions']
            self.assertEqual([e['execution'] for e in events],['executed','reused'])
            self.assertEqual(events[0]['result'],events[1]['result'])
            self.assertEqual(events[1]['reused_from_event'],trace.index(events[0]))
            self.assertNotIn('txn_006',json.dumps(events))
    def test_different_arguments_and_denied_requests_are_not_reused(self):
        bot=GroundedAssistant('customer_001',transport=scripted_turns([{}, {'record_id':'txn_001'}]))
        with patch.object(bot.tools,'transactions',wraps=bot.tools.transactions) as lookup:
            _,trace=bot.ask('Check these.')
            self.assertEqual(lookup.call_count,2)
        self.assertTrue(all(e['execution']=='executed' for e in trace if e.get('name')=='transactions'))
        bot=GroundedAssistant('customer_001',transport=scripted_turns([{'account_id':'account_002'},{'account_id':'account_002'}]))
        with patch.object(bot.tools,'transactions',wraps=bot.tools.transactions) as lookup:
            _,trace=bot.ask('Show that account.')
            self.assertEqual(lookup.call_count,2)
        events=[e for e in trace if e.get('name')=='transactions']
        self.assertTrue(all('error' in e['result'] for e in events))
        self.assertTrue(all(e.get('execution')!='reused' for e in events))
