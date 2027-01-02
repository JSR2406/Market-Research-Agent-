"""Synthetic evidence isolation across owner and selected documents."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api import evidence
from backend.core.portfolio_retrieval import Index
from backend.core.hybrid_retrieval import HybridIndex
import hashlib,json
import pytest

def test_bounded_retrieval_and_selected_documents(tmp_path):
    idx=Index(tmp_path/'evidence.db')
    try:
        idx.put('a','one',1,'cash flow expenses')
        idx.put('a','two',1,'cash flow expenses')
        idx.put('b','foreign',1,'cash flow expenses')
        assert [h[1] for h in idx.search('a','cash flow',document_ids=['one','foreign'])]==['one']
        hybrid=HybridIndex(idx,lambda texts:[[1.0,0.0]]*len(texts))
        assert [h[1] for h in hybrid.search('a','cash flow',document_ids=['two','foreign'])]==['two']
        assert idx.list_documents('a')==[{'document':'one','indexed_pages':1},{'document':'two','indexed_pages':1}]
        with pytest.raises(ValueError): idx.search('a','cash flow',document_ids=[])
        with idx.db: idx.db.executemany('INSERT INTO passages VALUES (?,?,?,?)',[('c','many',i,'cash flow') for i in range(1,2002)])
        with pytest.raises(ValueError): idx.search('c','cash flow')
    finally: idx.close()

def test_api_owner_document_listing_and_filter(monkeypatch,tmp_path):
    keys={'a':'a'*40,'b':'b'*40}
    monkeypatch.setenv('SAARTHI_WORKSPACE_KEYS',json.dumps({k:hashlib.sha256(v.encode()).hexdigest() for k,v in keys.items()}))
    monkeypatch.delenv('SAARTHI_REQUIRE_EXPIRING_KEYS',raising=False)
    monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'evidence.db'))
    app=FastAPI();app.include_router(evidence.router)
    with TestClient(app) as c:
        def h(owner): return {'Authorization':'Bearer '+keys[owner]}
        def upload(owner,content):
            r=c.post('/api/evidence/upload',headers=h(owner),files={'file':('source.txt',content,'text/plain')})
            assert r.status_code==200,r.text
            return r.json()['document']
        first=upload('a',b'cash flow expenses business planning')
        second=upload('a',b'cash flow expenses other source')
        foreign=upload('b',b'cash flow expenses confidential fixture')
        assert {x['document'] for x in c.get('/api/evidence/documents',headers=h('a')).json()['documents']}=={first,second}
        assert c.get('/api/evidence/documents').status_code==401
        r=c.post('/api/evidence/ask',headers=h('a'),json={'question':'cash flow expenses','document_ids':[first,foreign]})
        assert r.status_code==200,r.text
        assert {x['document'] for x in r.json()['evidence']}=={first}
        unknown=c.post('/api/evidence/ask',headers=h('a'),json={'question':'cash flow expenses','document_ids':[foreign]})
        assert unknown.status_code==200 and unknown.json()['status']=='insufficient_evidence'
        assert c.post('/api/evidence/ask',headers=h('a'),json={'question':'cash flow expenses','document_ids':[]}).status_code==422
