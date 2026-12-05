"""Bounded corrective retrieval; extractive answers, not an LLM judge."""
import re
STOP={"what","is","the","a","an","of","for","to","and","how","can","i","in","please"}
def terms(text):
    return set(re.findall(r"\w+",text.lower()))-STOP

def answer(index,owner,question,rewrite=None,max_attempts=3,min_coverage=.6):
    if not owner or not question.strip() or not 1<=max_attempts<=5 or not 0<min_coverage<=1:
        raise ValueError("invalid request")
    required=terms(question)
    trace=[]
    query=question
    seen=set()
    for attempt in range(max_attempts):
        if query in seen: break
        seen.add(query)
        hits=index.search(owner,query)
        graded=[(len(required & terms(h[3]))/max(1,len(required)),h) for h in hits]
        good=[h for coverage,h in graded if coverage>=min_coverage]
        trace.append({"attempt":attempt+1,"query":query,"retrieved":len(hits),"accepted":len(good)})
        if good:
            return {"status":"evidence_found","evidence":[{"document":h[1],"page":h[2],"excerpt":h[3]} for h in good],"trace":trace}
        if rewrite is None: break
        query=rewrite(question,query,tuple(trace))
        if not isinstance(query,str) or not query.strip() or len(query)>2000: break
    return {"status":"insufficient_evidence","evidence":[],"trace":trace}


def rewrite_keywords(question, query, trace):
    """Local deterministic fallback; never invent facts or access external services."""
    cleaned=" ".join(sorted(terms(question)))
    return cleaned if cleaned != query else ""
