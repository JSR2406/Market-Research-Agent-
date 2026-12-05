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
    def search(self,owner,query,limit=5):
        if not owner or not 1<=limit<=100: raise ValueError("invalid search")
        terms=set(re.findall(r"\w+",query.lower()))
        hits=[]
        for doc,page,text in self.db.execute("SELECT doc,page,text FROM passages WHERE owner=?",(owner,)):
            counts=Counter(re.findall(r"\w+",text.lower()))
            score=sum(math.log1p(counts[t]) for t in terms)
            if score: hits.append((score,doc,page,text))
        return sorted(hits,key=lambda h:(-h[0],h[1],h[2]))[:limit]
    def close(self): self.db.close()
