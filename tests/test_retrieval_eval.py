from backend.core.portfolio_retrieval import Index
from backend.core.retrieval_eval import evaluate

def test_retrieval_metrics(tmp_path):
    db=Index(tmp_path/'eval.db')
    try:
        db.put('a','loan',1,'working capital loan amount')
        db.put('b','secret',1,'working capital loan amount')
        cases=[{'owner':'a','question':'working capital','expected':[('loan',1)]},{'owner':'a','question':'unrelated','expected':[('loan',1)]}]
        assert evaluate(db,cases)=={'cases':2,'recall_at_k':.5,'mrr':.5,'k':5}
        assert all(h[1]!='secret' for h in db.search('a','loan'))
    finally: db.close()
