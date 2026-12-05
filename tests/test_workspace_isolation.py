import hashlib,json
from fastapi.testclient import TestClient
from backend.main import app
def test_workspace_isolation(monkeypatch,tmp_path):
    tokens={"alice":"a"*40,"bob":"b"*40}
    monkeypatch.setenv("SAARTHI_WORKSPACE_KEYS",json.dumps({k:hashlib.sha256(v.encode()).hexdigest() for k,v in tokens.items()}))
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(tmp_path/"db"))
    monkeypatch.setattr("backend.core.local_embeddings.configured_encoder",lambda:None)
    c=TestClient(app); base="/api/evidence/"
    a={"Authorization":"Bearer "+tokens["alice"]}; b={"Authorization":"Bearer "+tokens["bob"]}
    assert c.post(base+"upload",headers=a,files={"file":("a.txt",b"Loan amount 25000.","text/plain")}).status_code==200
    q={"question":"loan amount"}
    assert c.post(base+"ask",headers=a,json=q).json()["evidence"]
    assert not c.post(base+"ask",headers=b,json=q).json()["evidence"]
    for action in ("delegate","advisory"):
        assert c.post(base+action,headers=b,json=q).status_code==503
    assert c.post(base+"ask",json=q).status_code==401
    monkeypatch.setenv("SAARTHI_WORKSPACE_KEYS","invalid")
    assert c.post(base+"ask",headers=a,json=q).status_code==503
