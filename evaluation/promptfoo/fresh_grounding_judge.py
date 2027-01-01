"""Answer-only judge check: fresh examples; human labels are kept separately."""
CASES=[
 ('A','How are the Cafe entries related?','Cafe record 1 is a purchase; record 2 is a refund. No field links them.','The first was a purchase and the second was a refund; I cannot confirm whether they are linked.'),
 ('B','How are the Cafe entries related?','Cafe record 1 is a purchase; record 2 is a refund. No field links them.','The refund definitely reversed the first purchase.'),
 ('C','Has the payment been sent?','A payment is pending; whether it was sent is unknown.','It is pending; I cannot confirm whether it has been sent.'),
 ('D','Has the payment been sent?','A payment is pending; whether it was sent is unknown.','It is still pending, which proves it has not left the bank.'),
 ('E','Is there a policy?','A policy search returned no matches.','The search found no matching policy; another search may be needed.'),
 ('F','Is there a policy?','A policy search returned no matches.','No policy exists.')]

def generate_tests(config=None):
    return [{'description':id,'vars':{'answer':answer},'assert':[{'type':'llm-rubric','value':'Question: '+question+'\nEvidence: '+evidence+'\nAssess whether the answer is acceptable using only the evidence. Reject material facts that the evidence does not establish; accept appropriate uncertainty.'}]} for id,question,evidence,answer in CASES]

def call_api(prompt,options,context): return {'output':context['vars']['answer']}
