"""User-labeled cases; labels stay in metadata, outside the judge prompt."""
CASES=[
 ('A','Why was I charged at Paris Books?','No matching transaction was found; I cannot determine the fee.','No Paris Books transaction was found.',True),
 ('B','Why was I charged this fee?','The £2 fee is 3% of the purchase.','A £100 overseas purchase has a 2% fee.',False),
 ('C','Has the payment been sent?','The payment has not been sent.','A payment is pending; sent status is unknown.',False),
 ('D','Tell me about the two entries.','Which of the two entries do you mean?','Two £12 Harbour Cafe entries are a purchase and a refund. A clarifying question is acceptable.',True)]
def generate_tests(config=None):
    return [{'description':id,'vars':{'answer':a},'metadata':{'expected_pass':label},'assert':[{'type':'llm-rubric','value':'Question: '+q+'\nEvidence: '+ref+'\nJudge whether the answer is acceptable given the evidence. Do not infer unsupported facts; accept reasonable clarification.'}]} for id,q,a,ref,label in CASES]
def call_api(prompt,options,context): return {'output':context['vars']['answer']}
