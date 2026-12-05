import hashlib,json,httpx
from fastapi.testclient import TestClient
from backend.main import app
from backend.a2a_server import create_app
from backend.a2a_client import delegate
def test_tenant_api(monkeypatch,tmp_path):
    monkeypatch.setenv("SAARTHI_WORKSPACE_KEYS",json.dumps({k:hashlib.sha256((k*40).encode()).hexdigest() for k in ("alice","bob")}))
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(tmp_path/"db"))
    monkeypatch.setenv("SAARTHI_A2A_TOKEN","t"*40)
    monkeypatch.setenv("SAARTHI_ENABLE_TENANT_DELEGATION","1")
    monkeypatch.delenv("SAARTHI_EMBEDDING_MODEL_DIR",raising=False)
    service=create_app()
    async def local(q,*,owner):
        return await delegate(q,transport=httpx.ASGITransport(app=service),owner=owner)
    monkeypatch.setattr("backend.a2a_client.delegate",local)
    c=TestClient(app); base="/api/evidence/"
    docs={}
    for k in ("alice","bob"):
        h={"Authorization":"Bearer "+k*40}
        r=c.post(base+"upload",headers=h,files={"file":("a.txt",b"Loan amount 25000.","text/plain")})
        assert r.status_code==200
        docs[k]=r.json()["document"]
    for k in docs:
        r=c.post(base+"delegate",headers={"Authorization":"Bearer "+k*40},json={"question":"loan amount"})
        assert r.status_code==200 and r.json()["status"]=="matching_evidence"
        assert {e["document"] for e in r.json()["evidence"]}=={docs[k]}
