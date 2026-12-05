"""Owner-scoped hybrid lexical/vector ranking with an injectable encoder."""
import math
class HybridIndex:
    def __init__(self,index,encode): self.index=index; self.encode=encode
    def search(self,owner,query,limit=5):
        if not owner or not 1<=limit<=100: raise ValueError('invalid search')
        rows=self.index.db.execute('SELECT doc,page,text FROM passages WHERE owner=? ORDER BY doc,page LIMIT 2001',(owner,)).fetchall()
        if len(rows)>2000: raise ValueError('workspace exceeds local retrieval capacity')
        if not rows: return []
        vectors=list(self.encode([query]+[r[2] for r in rows]))
        if len(vectors)!=len(rows)+1: raise ValueError('encoder output count')
        q=list(vectors[0]); scores=[]
        for row,v in zip(rows,vectors[1:]):
            v=list(v)
            if not q or len(v)!=len(q) or not all(math.isfinite(x) for x in q+v): raise ValueError('invalid embedding')
            norm=math.sqrt(sum(x*x for x in q)*sum(x*x for x in v))
            score=sum(a*b for a,b in zip(q,v))/norm if norm else 0
            if score>0: scores.append((score,*row))
        scores.sort(key=lambda h:(-h[0],h[1],h[2]))
        fused={}
        for ranking in (self.index.search(owner,query,100),scores[:100]):
            for rank,h in enumerate(ranking,1):
                key=(h[1],h[2]); old=fused.get(key,(0,*h[1:])); fused[key]=(old[0]+1/(60+rank),*h[1:])
        return sorted(fused.values(),key=lambda h:(-h[0],h[1],h[2]))[:limit]
