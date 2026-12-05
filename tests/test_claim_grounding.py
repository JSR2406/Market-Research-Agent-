from backend.core.claim_grounding import verify_quotes,correct_quotes
E=[{"document":"d","page":1,"excerpt":"Loan amount 25000."}]
def test_wrong_amount():
    assert verify_quotes([{"document":"d","page":1,"quote":"Loan amount 50000."}],E)["status"]=="review_required"
def test_correction():
    def propose(e,feedback):
        return [{"document":"d","page":1,"quote":"Loan amount 25000." if feedback else "Loan amount 50000."}]
    r=correct_quotes(propose,E)
    assert r["attempts"]==2 and r["status"]=="quoted_evidence"
def test_wrong_source():
    r=correct_quotes(lambda *_:[{"document":"other","page":1,"quote":"Loan amount 25000."}],E,2)
    assert not r["accepted"] and r["attempts"]==2
