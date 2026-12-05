import json
from starlette.testclient import TestClient
from backend.a2a_server import create_app
from backend.core.portfolio_retrieval import Index

def test_a2a_http(tmp_path,monkeypatch):
    path=tmp_path/'a2a.db'; db=Index(path); db.put('private-workspace','loan',1,'working capital loan amount'); db.close()
    monkeypatch.setenv('SAARTHI_A2A_TOKEN','t'*40)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(path)); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    with TestClient(create_app(),headers={'Authorization':'Bearer '+'t'*40}) as client:
        card=client.get('/.well-known/agent-card.json'); assert card.status_code==200
        response=client.post('/',json={'jsonrpc':'2.0','id':'1','method':'message/send','params':{'message':{'kind':'message','messageId':'m1','role':'user','parts':[{'kind':'text','text':'loan amount'}]}}})
        assert response.status_code==200
        body=response.json(); assert 'error' not in body,body
        result=json.loads(body['result']['parts'][0]['text']); assert result['status']=='evidence_found'; assert result['evidence'][0]['document']=='loan'
