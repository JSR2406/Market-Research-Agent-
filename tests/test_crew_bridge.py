import json,subprocess
from backend.core import crew_bridge

def test_bridge(monkeypatch):
    def fake(args,**kw):
        assert kw['timeout']==180
        assert 'OPENAI_API_KEY' not in kw['env']
        assert json.loads(kw['input'])['question']=='loan'
        return subprocess.CompletedProcess(args,0,json.dumps({'status':'unverified_advisory','review_required':True}),'')
    monkeypatch.setattr(subprocess,'run',fake)
    assert crew_bridge.run_crew('loan',[])['review_required']
