from conversational_rag import ConversationalRAG
from uuid import uuid4
import re
CASES=[('What is the Professional plan price?',r'\b499\b'),('How many paid leaves do employees receive?',r'\b20\b'),('How long does refund processing take?',r'\b5\s*(?:to|[-–])\s*7\b'),('Who is the CEO?',r'could not find|not (?:available|provided|mentioned|specified)')]
def main():
    a=ConversationalRAG('eval_'+uuid4().hex); passed=0
    try:
        for q,pattern in CASES:
            a.clear_history(); result=a.ask(q); ok=bool(re.search(pattern,result['answer'],re.I)); passed+=ok
            print('PASS' if ok else 'FAIL',q,result['answer'],sep='\n')
    finally: a.clear_history()
    print(f'Heuristic checks: {passed}/{len(CASES)}; manually verify citations and accuracy.')
    return int(passed!=len(CASES))
if __name__=='__main__': raise SystemExit(main())
