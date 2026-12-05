"""LangGraph corrective evidence workflow. No generated factual claims."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from backend.core.corrective_rag import terms

class State(TypedDict, total=False):
    owner: str
    question: str
    query: str
    attempts: int
    evidence: list
    trace: list
    status: str

def build_graph(index, rewrite=None, max_attempts=3):
    if not 1<=max_attempts<=5: raise ValueError("invalid attempts")
    def retrieve(s):
        q=s.get("query",s["question"])
        required=terms(s["question"])
        hits=index.search(s["owner"],q)
        evidence=[{"document":h[1],"page":h[2],"excerpt":h[3]} for h in hits if len(required & terms(h[3]))/max(1,len(required))>=.6]
        return {"query":q,"attempts":s.get("attempts",0)+1,"evidence":evidence,"trace":s.get("trace",[])+[{"query":q,"accepted":len(evidence)}]}
    def route(s):
        if s["evidence"]: return "finish"
        if s["attempts"]>=max_attempts or rewrite is None: return "finish"
        return "rewrite"
    def revise(s):
        q=rewrite(s["question"],s["query"],tuple(s["trace"]))
        if not isinstance(q,str) or not q.strip() or len(q)>2000 or q in [t["query"] for t in s["trace"]]:
            return {"attempts":max_attempts}
        return {"query":q}
    def finish(s):
        return {"status":"evidence_found" if s["evidence"] else "insufficient_evidence"}
    g=StateGraph(State)
    g.add_node("retrieve",retrieve)
    g.add_node("rewrite",revise)
    g.add_node("finish",finish)
    g.add_edge(START,"retrieve")
    g.add_conditional_edges("retrieve",route,{"finish":"finish","rewrite":"rewrite"})
    g.add_conditional_edges("rewrite",lambda s:"finish" if s["attempts"]>=max_attempts else "retrieve",{"finish":"finish","retrieve":"retrieve"})
    g.add_edge("finish",END)
    return g.compile()
