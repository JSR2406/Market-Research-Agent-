from backend.core.portfolio_retrieval import Index
from backend.core.evidence_tools import search_evidence

def test_operator_tool(tmp_path,monkeypatch):
    path=tmp_path/'evidence.db'; db=Index(path)
    db.put('private-workspace','loan',1,'loan amount 5000'); db.put('other','secret',1,'loan amount 9000'); db.close()
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(path)); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    assert [e['document'] for e in search_evidence('loan amount')['evidence']]==['loan']
