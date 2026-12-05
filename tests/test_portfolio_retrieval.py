from backend.core.portfolio_retrieval import Index
def test_isolation(tmp_path):
    idx=Index(tmp_path/"rag.db")
    idx.put("a","d",1,"loan loan eligibility")
    idx.put("b","secret",1,"loan")
    assert [h[1] for h in idx.search("a","loan")]==["d"]
    assert not idx.search("c","loan")
    idx.close()
