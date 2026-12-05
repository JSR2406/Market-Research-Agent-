import asyncio
from backend.core.crew_graph import build_advisory_graph

def test_gate():
    calls=[]
    def worker(q,e): calls.append(e); return {'status':'unverified_advisory'}
    g=build_advisory_graph(worker)
    assert asyncio.run(g.ainvoke({'status':'needs_review'}))['advisory']['review_required']; assert not calls
    a={'document':'d','page':1,'excerpt':'loan'}; b={'document':'x','page':1,'excerpt':'extra'}
    result=asyncio.run(g.ainvoke({'status':'matching_evidence','question':'loan','primary':{'evidence':[a,b]},'verification':{'evidence':[a]}}))
    assert calls==[[a]]; assert result['advisory']['review_required']

def test_failure():
    def worker(q,e): raise RuntimeError('failed')
    a={'document':'d','page':1,'excerpt':'loan'}
    result=asyncio.run(build_advisory_graph(worker).ainvoke({'status':'matching_evidence','question':'loan','primary':{'evidence':[a]},'verification':{'evidence':[a]}}))
    assert result['advisory']=={'status':'unavailable','review_required':True}
