from backend.core.portfolio_retrieval import Index
from backend.core.hybrid_retrieval import HybridIndex

def test_hybrid_owner_and_synonym(tmp_path):
    db=Index(tmp_path/'hybrid.db')
    try:
        db.put('a','loan',1,'credit'); db.put('b','secret',1,'credit'); db.put('a','other',1,'fruit')
        def encode(texts): return [[1,0] if t in ('loan','credit') else [0,1] for t in texts]
        assert [h[1] for h in HybridIndex(db,encode).search('a','loan')]==['loan']
    finally: db.close()
