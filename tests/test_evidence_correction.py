from fastapi.testclient import TestClient
from backend.main import app
def test_api_retries(monkeypatch,tmp_path):
    monkeypatch.setenv("SAARTHI_EVIDENCE_TOKEN","x"*40)
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(tmp_path/"db"))
    monkeypatch.setattr("backend.core.local_embeddings.configured_encoder",lambda:None)
    r=TestClient(app).post("/api/evidence/ask",headers={"Authorization":"Bearer "+"x"*40},json={"question":"What is loan eligibility?"})
    assert r.status_code==200
    assert r.json()["status"]=="insufficient_evidence"
    assert len(r.json()["trace"])==2
