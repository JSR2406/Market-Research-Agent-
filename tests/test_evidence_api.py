from fastapi.testclient import TestClient
from backend.main import app

def test_private_evidence(monkeypatch,tmp_path):
    token='x'*40
    monkeypatch.setenv('SAARTHI_EVIDENCE_TOKEN',token)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'test.db'))
    c=TestClient(app)
    assert c.post('/api/evidence/ask',json={'question':'loan amount'}).status_code==401
    h={'Authorization':'Bearer '+token}
    r=c.post('/api/evidence/upload',headers=h,files={'file':('a.txt',b'Loan amount is 5000 rupees.','text/plain')})
    assert r.status_code==200,r.text
    a=c.post('/api/evidence/ask',headers=h,json={'question':'loan amount'})
    assert a.status_code==200,a.text
    assert a.json()['evidence'][0]['document']==r.json()['document']
    assert c.post('/api/evidence/ask',headers=h,json={'question':'unrelated dinosaur'}).json()['status']=='insufficient_evidence'
