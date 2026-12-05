import asyncio
from backend.core.agent_execution import bounded_call
from backend.core.delegation_graph import build_delegation_graph

def test_timeout():
    async def slow(q): await asyncio.sleep(1)
    assert asyncio.run(bounded_call('test',slow,'private',timeout=.01))['status']=='unavailable'

def test_failure_requires_review():
    async def failed(q): raise RuntimeError('private error')
    async def good(q): return {'status':'evidence_found','evidence':[{'document':'d','page':1,'excerpt':'loan'}]}
    result=asyncio.run(build_delegation_graph(good,failed).ainvoke({'question':'loan'}))
    assert result['status']=='needs_review'; assert result['verification']['status']=='unavailable'
