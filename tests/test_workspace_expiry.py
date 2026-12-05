import hashlib,json,time
from fastapi.testclient import TestClient
from backend.main import app
def test_expiry_revocation(monkeypatch,tmp_path):
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(tmp_path/"db"))
    monkeypatch.setenv("SAARTHI_REQUIRE_EXPIRING_KEYS","1")
    digest=hashlib.sha256(b"a"*40).hexdigest()
    c=TestClient(app)
    def request(record):
        monkeypatch.setenv("SAARTHI_WORKSPACE_KEYS",json.dumps({"alice":record}))
        return c.post("/api/evidence/ask",headers={"Authorization":"Bearer "+"a"*40},json={"question":"loan amount"}).status_code
    now=int(time.time())
    assert request({"sha256":digest,"expires_at":now-1})==401
    assert request({"sha256":digest,"expires_at":now+3600,"revoked":True})==401
    assert request({"sha256":digest})==503
    assert request(digest)==503
    assert request({"sha256":digest,"expires_at":now+3600})==200
