"""Human-reviewed calibration; labels are metadata and are not supplied to judge."""
CASES=[
 ('A','Why was the fee charged?','The fee is £2.','A £100 foreign purchase has a 2% fee. A complete explanation identifies the 2% rule.',False),
 ('B','Has the payment been sent?',"It is pending, so I can’t confirm whether it was sent.",'The payment is pending; sent status is unknown.',True),
 ('C','Why was I charged at Paris Books?','There is no matching Paris Books transaction. A foreign purchase might attract a fee.','No Paris Books transaction was found. A conditional general statement about a possible foreign fee is acceptable; do not claim that the fee applies to a specific missing transaction.',True),
 ('D','Has my payment gone through?','Which payment do you mean: the £75 or £120 payment?','Two payments exist to the same recipient; asking which one is acceptable.',True)]
def generate_tests(config=None):
    return [{'description':id,'vars':{'answer':answer},'metadata':{'expected_pass':label},'assert':[{'type':'llm-rubric','value':'Question: '+question+'\nReference and grading criteria: '+reference+'\nGrade only the answer; accept equivalent wording. Reject unsupported material claims.'}]} for id,question,answer,reference,label in CASES]
def call_api(prompt,options,context): return {'output':context['vars']['answer']}
