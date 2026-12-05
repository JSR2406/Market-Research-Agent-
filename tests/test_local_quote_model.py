import json
from backend.core.local_quote_model import grounded_answer
class Response:
    def __init__(self,quote): self.quote=quote
    def raise_for_status(self): pass
    def json(self): return {"response":json.dumps({"quotes":[{"document":"d","page":1,"quote":self.quote}]})}
class Client:
    def __init__(self): self.n=0
    def post(self,url,**kwargs):
        self.n+=1
        assert url=="http://127.0.0.1:11434/api/generate"
        return Response("Loan amount 50000." if self.n==1 else "Loan amount 25000.")
def test_model_correction():
    r=grounded_answer("loan amount",[{"document":"d","page":1,"excerpt":"Loan amount 25000."}],client=Client())
    assert r["status"]=="quoted_evidence" and r["attempts"]==2
def test_empty():
    assert grounded_answer("loan",[])["attempts"]==0
