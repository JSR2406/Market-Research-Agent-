from backend.core.agent_execution import bounded_call
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
class State(TypedDict,total=False):
    question:str
    primary:dict
    verification:dict
    status:str

def build_delegation_graph(primary,verifier):
    async def retrieve(s): return {'primary':await bounded_call('mcp.retrieve',primary,s['question'])}
    async def verify(s): return {'verification':await bounded_call('a2a.verify',verifier,s['question'])}
    def reconcile(s):
        def refs(r): return {(e['document'],e['page'],e['excerpt']) for e in r['evidence']}
        shared=refs(s['primary']) & refs(s['verification'])
        return {'status':'matching_evidence' if shared else 'needs_review'}
    g=StateGraph(State); g.add_node('retrieve',retrieve); g.add_node('verify',verify); g.add_node('reconcile',reconcile)
    g.add_edge(START,'retrieve'); g.add_edge('retrieve','verify'); g.add_edge('verify','reconcile'); g.add_edge('reconcile',END)
    return g.compile()
