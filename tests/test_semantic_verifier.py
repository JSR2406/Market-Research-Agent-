from backend.core.semantic_verifier import verify_claim
def test_supported():
    assert verify_claim("Loan is 25000","Loan amount is 25000 rupees",predict=lambda e,c:{"entailment":.98,"neutral":.01,"contradiction":.01})["status"]=="supported"
def test_contradicted():
    assert verify_claim("Approval guaranteed","Approval not guaranteed",predict=lambda e,c:{"entailment":.01,"neutral":.01,"contradiction":.98})["status"]=="contradicted"
def test_uncertain():
    assert verify_claim("Rate is 5%","Loan is 25000",predict=lambda e,c:{"entailment":.1,"neutral":.8,"contradiction":.1})["status"]=="review_required"
def test_unavailable(monkeypatch):
    monkeypatch.delenv("SAARTHI_NLI_MODEL_DIR",raising=False)
    assert verify_claim("claim","evidence")["status"]=="verifier_unavailable"
def test_invalid_scores():
    assert verify_claim("claim","evidence",predict=lambda e,c:{"entailment":float("nan"),"neutral":0,"contradiction":0})["status"]=="review_required"
