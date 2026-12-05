from fastapi.testclient import TestClient
from backend.main import app
def test_grounded_endpoint(monkeypatch,tmp_path):
    monkeypatch.setenv("SAARTHI_EVIDENCE_TOKEN","x"*40)
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(tmp_path/"db"))
    monkeypatch.setenv("SAARTHI_ENABLE_LOCAL_GROUNDING","1")
    monkeypatch.setattr("backend.core.local_embeddings.configured_encoder",lambda:None)
    from backend.core.claim_grounding import verify_quotes
    monkeypatch.setattr("backend.core.local_quote_model.grounded_answer",lambda q,e:verify_quotes([{"document":r["document"],"page":r["page"],"quote":r["excerpt"]} for r in e],e))
    c=TestClient(app); h={"Authorization":"Bearer "+"x"*40}
    assert c.post("/api/evidence/grounded",json={"question":"loan amount"}).status_code==401
    assert c.post("/api/evidence/upload",headers=h,files={"file":("a.txt",b"Loan amount 25000.","text/plain")}).status_code==200
    r=c.post("/api/evidence/grounded",headers=h,json={"question":"loan amount"})
    assert r.status_code==200 and r.json()["status"]=="quoted_evidence" and r.json()["review_required"]
    monkeypatch.delenv("SAARTHI_ENABLE_LOCAL_GROUNDING")
    assert c.post("/api/evidence/grounded",headers=h,json={"question":"loan amount"}).status_code==503
