import pytest
from backend.core import crew_advisory as c

def test_budget():
    with pytest.raises(ValueError): c.run_advisory('q',['x'*21000])

def test_review_required(monkeypatch):
    class Fake:
        def kickoff(self,inputs):
            return type('Result',(),{'pydantic':c.AdvisoryOutput(observations=['example'],missing_information=[],review_required=False)})()
    monkeypatch.setattr(c,'build_crew',lambda:Fake())
    assert c.run_advisory('q',[])['review_required'] is True
