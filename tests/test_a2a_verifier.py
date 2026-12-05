from backend.a2a_verifier import agent_card,verify
from backend.core.portfolio_retrieval import Index

def test_card():
    card=agent_card(); assert card.skills[0].id=='verify-evidence'; assert not card.capabilities.streaming

def test_verify(tmp_path,monkeypatch):
    path=tmp_path/'verify.db'; db=Index(path); db.put('private-workspace','d',1,'working capital loan amount'); db.close()
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(path)); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    assert verify('loan amount')['status']=='evidence_found'
    assert verify('unrelated fruit')['status']=='insufficient_evidence'
