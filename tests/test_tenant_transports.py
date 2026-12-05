import asyncio
import httpx
from backend.core.portfolio_retrieval import Index
from backend.mcp_client import find_evidence
from backend.a2a_client import delegate
from backend.a2a_server import create_app

def test_concurrent_tenant_transports(monkeypatch,tmp_path):
    path=tmp_path/"db"
    monkeypatch.setenv("SAARTHI_EVIDENCE_DB",str(path))
    monkeypatch.setenv("SAARTHI_A2A_TOKEN","t"*40)
    monkeypatch.delenv("SAARTHI_EMBEDDING_MODEL_DIR",raising=False)
    db=Index(path)
    db.put_document("alice","a",["Loan amount 25000."])
    db.put_document("bob","b",["Loan amount 90000."])
    db.close()
    async def run():
        transport=httpx.ASGITransport(app=create_app())
        results=await asyncio.gather(find_evidence("loan amount",owner="alice"),find_evidence("loan amount",owner="bob"),delegate("loan amount",transport=transport,owner="alice"),delegate("loan amount",transport=transport,owner="bob"))
        for result,expected in zip(results,["a","b","a","b"]):
            assert {e["document"] for e in result["evidence"]}=={expected}
    asyncio.run(run())
