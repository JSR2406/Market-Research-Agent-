import json,subprocess
from backend.core import crew_bridge

def test_bridge(monkeypatch):
    def fake(args,**kw):
        assert kw['timeout']==180
        assert 'OPENAI_API_KEY' not in kw['env']
        assert json.loads(kw['input'])['question']=='loan'
        return subprocess.CompletedProcess(args,0,json.dumps({'status':'unverified_advisory','review_required':True}),'')
    # The worker is already mocked; do not require Windows or a CrewAI install.
    original_is_file = crew_bridge.Path.is_file
    def is_file(path):
        if tuple(path.parts[-3:]) == ('.venv-crew', 'Scripts', 'python.exe'):
            return True
        return original_is_file(path)
    monkeypatch.setattr(crew_bridge.Path, 'is_file', is_file)
    monkeypatch.setattr(subprocess,'run',fake)
    assert crew_bridge.run_crew('loan',[])['review_required']
