from backend.core.corrective_graph import build_graph
from backend.core.portfolio_retrieval import Index
def test_graph_retry(tmp_path):
    idx=Index(tmp_path/"db")
    idx.put("a","scheme",1,"loan eligibility")
    class Limited:
        def search(self,owner,q):
            return [] if q.startswith("What") else idx.search(owner,q)
    g=build_graph(Limited(),lambda *_:"loan eligibility")
    r=g.invoke({"owner":"a","question":"What is loan eligibility?"})
    assert r["status"]=="evidence_found" and r["attempts"]==2
    assert g.invoke({"owner":"b","question":"loan eligibility"})["status"]=="insufficient_evidence"
    idx.close()
def test_graph_bound(tmp_path):
    idx=Index(tmp_path/"db")
    r=build_graph(idx,lambda q,last,t:last+" retry",2).invoke({"owner":"a","question":"loan"})
    assert r["attempts"]==2 and not r["evidence"]
    idx.close()
