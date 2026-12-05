from backend.core.portfolio_retrieval import Index
from backend.core.evidence_tools import search_evidence
from backend.a2a_verifier import verify
def test_scoped_tools(monkeypatch,tmp_path):
    path=tmp_path/"db"
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(path))
    monkeypatch.delenv("SAARTHI_EMBEDDING_MODEL_DIR",raising=False)
    db=Index(path)
    db.put_document("alice","a",["Loan amount 25000."])
    db.put_document("bob","b",["Loan amount 90000."])
    db.close()
    assert {e["document"] for e in search_evidence("loan amount",owner="alice")["evidence"]}=={"a"}
    assert {e["document"] for e in verify("loan amount",owner="bob")["evidence"]}=={"b"}
    assert not search_evidence("loan amount")["evidence"]
