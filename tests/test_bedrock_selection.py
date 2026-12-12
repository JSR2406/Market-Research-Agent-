from fastapi.testclient import TestClient
from backend.main import app
from backend.core.bedrock_grounded import select_evidence

def test_bedrock_route(monkeypatch,tmp_path):
    monkeypatch.delenv('SAARTHI_WORKSPACE_KEYS',raising=False)
    monkeypatch.setenv('SAARTHI_EVIDENCE_TOKEN','t'*40)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'test.db'))
    monkeypatch.setenv('SAARTHI_ENABLE_BEDROCK_SELECTION','1')
    monkeypatch.delenv('SAATHI_BEDROCK_MODEL_ID',raising=False)
    c=TestClient(app); h={'Authorization':'Bearer '+'t'*40}
    q={'question':'loan amount','allow_provider_processing':True}
    assert c.post('/api/evidence/bedrock/select',json=q).status_code==401
    assert c.post('/api/evidence/bedrock/select',headers=h,json={'question':'loan amount'}).status_code==403
    assert c.post('/api/evidence/upload',headers=h,files={'file':('a.txt',b'Loan amount is 5000 rupees.','text/plain')}).status_code==200
    result=c.post('/api/evidence/bedrock/select',headers=h,json=q)
    assert result.status_code==200 and result.json()['mode']=='deterministic_review'
    assert result.json()['evidence'] and result.json()['human_approval_required']

def test_provider_cannot_invent_evidence():
    class Fake:
        def converse(self,**kwargs):
            return {'output':{'message':{'content':[{'text':'{"evidence_ids":["fake"]}'}]}}}
    r=select_evidence('loan',[{'id':'1','summary':'a'}],client=Fake(),model_id='fixture')
    assert r['evidence_ids']==['1'] and r['mode']=='deterministic_review'