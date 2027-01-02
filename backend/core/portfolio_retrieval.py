import sqlite3,re,math
from collections import Counter
class Index:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS passages(owner TEXT, doc TEXT, page INTEGER, text TEXT, PRIMARY KEY(owner,doc,page))")
    def put(self,owner,doc,page,text):
        if not owner or not doc or page<1 or not text.strip(): raise ValueError("invalid passage")
        with self.db: self.db.execute("INSERT OR REPLACE INTO passages VALUES(?,?,?,?)",(owner,doc,page,text))
    def put_document(self,owner,doc,pages):
        rows=[(owner,doc,n,text) for n,text in enumerate(pages,1) if text.strip()]
        if not owner or not doc or not rows: raise ValueError('invalid document')
        with self.db:
            self.db.execute('DELETE FROM passages WHERE owner=? AND doc=?',(owner,doc))
            self.db.executemany('INSERT INTO passages VALUES(?,?,?,?)',rows)
    def list_documents(self, owner):
        if not owner: raise ValueError('owner required')
        rows=self.db.execute('SELECT doc,COUNT(*) FROM passages WHERE owner=? GROUP BY doc ORDER BY doc LIMIT 201',(owner,)).fetchall()
        if len(rows)>200: raise ValueError('workspace exceeds document-list capacity')
        return [{'document':doc,'indexed_pages':count} for doc,count in rows]
    def bounded_rows(self, owner, document_ids=None):
        if not owner: raise ValueError('owner required')
        params=[owner]
        sql='SELECT doc,page,text FROM passages WHERE owner=?'
        if document_ids is not None:
            if not 1<=len(document_ids)<=20 or any(not isinstance(doc,str) or not doc or len(doc)>128 for doc in document_ids):
                raise ValueError('invalid document filter')
            sql+=' AND doc IN ('+','.join('?' for _ in document_ids)+')'
            params.extend(document_ids)
        rows=self.db.execute(sql+' ORDER BY doc,page LIMIT 2001',params).fetchall()
        if len(rows)>2000: raise ValueError('workspace exceeds local retrieval capacity')
        return rows
    def search(self,owner,query,limit=5, *, document_ids=None):
        if not owner or not 1<=limit<=100: raise ValueError("invalid search")
        terms=set(re.findall(r"\w+",query.lower()))
        hits=[]
        for doc,page,text in self.bounded_rows(owner,document_ids):
            counts=Counter(re.findall(r"\w+",text.lower()))
            score=sum(math.log1p(counts[t]) for t in terms)
            if score: hits.append((score,doc,page,text))
        return sorted(hits,key=lambda h:(-h[0],h[1],h[2]))[:limit]
    def close(self): self.db.close()
