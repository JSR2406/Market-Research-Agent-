import asyncio,httpx
from backend.a2a_client import delegate
from backend.a2a_server import create_app
from backend.mcp_client import find_evidence
from backend.core.delegation_graph import build_delegation_graph
from backend.core.portfolio_retrieval import Index

def test_delegation(tmp_path,monkeypatch):
    path=tmp_path/'delegate.db'; db=Index(path); db.put('private-workspace','loan',1,'working capital loan amount'); db.close()
    monkeypatch.setenv('SAARTHI_A2A_TOKEN','t'*40)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(path)); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    async def verify(q): return await delegate(q,httpx.ASGITransport(app=create_app()))
    result=asyncio.run(build_delegation_graph(find_evidence,verify).ainvoke({'question':'loan amount'}))
    assert result['status']=='matching_evidence'
