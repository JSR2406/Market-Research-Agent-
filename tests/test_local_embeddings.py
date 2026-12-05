from backend.core.local_embeddings import configured_encoder
from fastapi.testclient import TestClient
from backend.main import app

def test_unconfigured_encoder(monkeypatch):
    monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    assert configured_encoder() is None

def test_invalid_encoder_fails_closed(monkeypatch,tmp_path):
    monkeypatch.setenv('SAARTHI_EMBEDDING_MODEL_DIR',str(tmp_path/'missing'))
    monkeypatch.setenv('SAARTHI_EVIDENCE_TOKEN','a'*40)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'test.db'))
    assert TestClient(app).post('/api/evidence/ask',headers={'Authorization':'Bearer '+'a'*40},json={'question':'loan'}).status_code==503
