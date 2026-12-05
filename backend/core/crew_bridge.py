"""Bounded subprocess bridge for optional CrewAI execution."""
import os,json,subprocess
from pathlib import Path

def run_crew(question,evidence):
    root=Path(__file__).resolve().parents[2]
    executable=root/'.venv-crew'/'Scripts'/'python.exe'
    if not executable.is_file(): raise RuntimeError('CrewAI environment unavailable')
    payload=json.dumps({'question':question,'evidence':evidence},ensure_ascii=True)
    if len(payload)>30000: raise ValueError('Crew input exceeds budget')
    env={k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','USERPROFILE','APPDATA','LOCALAPPDATA')}
    env.update({'SAARTHI_CREW_MODEL':os.getenv('SAARTHI_CREW_MODEL','ollama/qwen2.5:3b'),'SAARTHI_CREW_PROCESS':os.getenv('SAARTHI_CREW_PROCESS','sequential'),'OTEL_SDK_DISABLED':'true','CREWAI_DISABLE_TELEMETRY':'true'})
    result=subprocess.run([str(executable),'-m','backend.crew_worker'],input=payload,text=True,encoding='utf-8',capture_output=True,cwd=root,env=env,timeout=180)
    if result.returncode: raise RuntimeError('Crew execution failed')
    data=json.loads(result.stdout)
    if data.get('status')!='unverified_advisory' or data.get('review_required') is not True: raise ValueError('Invalid crew result')
    return data
