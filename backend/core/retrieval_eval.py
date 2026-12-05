"""Offline retrieval evaluation using explicit expected document identifiers."""
def evaluate(index, cases, k=5):
    if not cases or not 1 <= k <= 100: raise ValueError('invalid evaluation')
    recall=[]; reciprocal=[]
    for case in cases:
        expected=set(case['expected'])
        if not expected: raise ValueError('expected evidence required')
        found=[(h[1],h[2]) for h in index.search(case['owner'],case['question'],k)]
        recall.append(len(expected.intersection(found))/len(expected))
        reciprocal.append(next((1/i for i,h in enumerate(found,1) if h in expected),0))
    return {'cases':len(cases),'recall_at_k':sum(recall)/len(cases),'mrr':sum(reciprocal)/len(cases),'k':k}
