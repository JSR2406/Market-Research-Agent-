import asyncio
from backend.core.portfolio_retrieval import Index
from backend.mcp_client import find_evidence

def test_mcp_roundtrip(tmp_path,monkeypatch):
    path=tmp_path/'mcp.db'; db=Index(path)
    db.put('private-workspace','loan',1,'working capital loan amount 5000'); db.put('other','secret',1,'working capital loan amount 9000'); db.close()
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(path)); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    result=asyncio.run(find_evidence('loan amount'))
    assert result['status']=='evidence_found'
    assert [e['document'] for e in result['evidence']]==['loan']
