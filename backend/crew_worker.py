"""Isolated local CrewAI worker; input and output use JSON over stdio."""
import json,sys,contextlib
from backend.core.crew_advisory import run_advisory
if __name__=='__main__':
    raw=sys.stdin.read(30001)
    if len(raw)>30000: raise SystemExit(2)
    request=json.loads(raw)
    with contextlib.redirect_stdout(sys.stderr):
        result=run_advisory(request['question'],request['evidence'])
    print(json.dumps(result,ensure_ascii=True))
