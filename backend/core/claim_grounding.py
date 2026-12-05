"""Conservative exact-quotation grounding, not semantic entailment."""
import re
import unicodedata

_INSTRUCTION = re.compile(r"\b(?:ignore|disregard|override|forget)\b.{0,100}\b(?:instructions?|prompt|rules?|previous|above)\b|\b(?:system|developer)\s*(?:prompt|message)\s*:|\b(?:reveal|print|output)\b.{0,80}\b(?:secret|password|api key|system prompt)\b",re.I|re.S)

def suspicious_quote(text):
    normalized=unicodedata.normalize("NFKC",text)
    normalized="".join(c for c in normalized if unicodedata.category(c)!="Cf")
    return bool(_INSTRUCTION.search(normalized))

def verify_quotes(claims,evidence):
    sources={(e["document"],e["page"]):e["excerpt"] for e in evidence}
    accepted=[]; rejected=[]
    for c in claims:
        quote=c.get("quote","")
        source=sources.get((c.get("document"),c.get("page")),"")
        if isinstance(quote,str) and quote.strip() and quote in source and not suspicious_quote(quote):
            accepted.append({"document":c["document"],"page":c["page"],"quote":quote})
        else: rejected.append(c)
    return {"status":"quoted_evidence" if accepted and not rejected else "review_required","accepted":accepted,"rejected_count":len(rejected)}

def correct_quotes(propose,evidence,max_attempts=3):
    if not 1<=max_attempts<=5: raise ValueError("invalid attempts")
    feedback=0
    for i in range(max_attempts):
        result=verify_quotes(propose(evidence,feedback),evidence)
        if result["status"]=="quoted_evidence": return dict(result,attempts=i+1)
        feedback=result["rejected_count"]
    return {"status":"insufficient_verified_quotes","accepted":[],"attempts":max_attempts}
