from starlette.testclient import TestClient
from backend.a2a_server import create_app

def test_auth(monkeypatch):
    monkeypatch.delenv('SAARTHI_A2A_TOKEN',raising=False)
    with TestClient(create_app()) as client:
        path='/.well-known/agent-card.json'
        assert client.get(path).status_code==503
        monkeypatch.setenv('SAARTHI_A2A_TOKEN','t'*40)
        assert client.get(path).status_code==401
        assert client.get(path,headers={'Authorization':'Bearer wrong'}).status_code==401
        assert client.get(path,headers={'Authorization':'Bearer '+'t'*40}).status_code==200
