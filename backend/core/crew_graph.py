"""Optional advisory graph: only cross-checked evidence reaches the crew."""
import asyncio
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from backend.core.crew_bridge import run_crew
class State(TypedDict,total=False):
    question:str
    status:str
    primary:dict
    verification:dict
    advisory:dict

def build_advisory_graph(worker=run_crew):
    def route(s): return 'advise' if s.get('status')=='matching_evidence' else 'review'
    async def advise(s):
        try:
            verified={(e['document'],e['page'],e['excerpt']) for e in s['verification']['evidence']}
            shared=[e for e in s['primary']['evidence'] if (e['document'],e['page'],e['excerpt']) in verified]
            if not shared: return {'advisory':{'status':'needs_review','review_required':True}}
            result=await asyncio.to_thread(worker,s['question'],shared)
            return {'advisory':{**result,'review_required':True}}
        except Exception: return {'advisory':{'status':'unavailable','review_required':True}}
    def review(s): return {'advisory':{'status':'needs_review','review_required':True}}
    g=StateGraph(State); g.add_node('advise',advise); g.add_node('review',review); g.add_conditional_edges(START,route,{'advise':'advise','review':'review'}); g.add_edge('advise',END); g.add_edge('review',END); return g.compile()
