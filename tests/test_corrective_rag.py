from backend.core.corrective_rag import answer
from backend.core.portfolio_retrieval import Index

def test_correction(tmp_path):
    idx=Index(tmp_path/"db")
    idx.put("a","scheme",1,"loan eligibility collateral")
    # Initial lexical ranking misses relevant passage due to a deliberately limited retriever.
    class Limited:
        def search(self,owner,query):
            return [] if query.startswith("What") else idx.search(owner,query)
    r=answer(Limited(),"a","What is loan eligibility?",lambda *_:"loan eligibility")
    assert r["status"]=="evidence_found"
    assert len(r["trace"])==2
    assert r["evidence"][0]["page"]==1
    idx.close()

def test_abstain_and_isolate(tmp_path):
    idx=Index(tmp_path/"db")
    idx.put("b","private",1,"loan eligibility")
    r=answer(idx,"a","loan eligibility",lambda *_:"loan eligibility")
    assert r["status"]=="insufficient_evidence"
    assert not r["evidence"]
    idx.close()

def test_bounded(tmp_path):
    idx=Index(tmp_path/"db")
    r=answer(idx,"a","loan eligibility",lambda q,last,t:last+" retry",max_attempts=2)
    assert len(r["trace"])==2
    idx.close()
