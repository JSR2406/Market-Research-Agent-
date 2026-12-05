import os,sys,secrets,tempfile,subprocess,time
from pathlib import Path
import httpx
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,SAARTHI_EVIDENCE_TOKEN=secrets.token_hex(32),SAARTHI_A2A_TOKEN=secrets.token_hex(32),SAARTHI_EVIDENCE_DB=str(Path(tmp)/'evidence.db'))
    env.pop('SAARTHI_EMBEDDING_MODEL_DIR',None)
    env['LLM_PROVIDER_PRIORITY']='ollama'
    processes=[]
    try:
        for module,port in [('backend.a2a_server:create_app',8011),('backend.main:app',8000)]:
            args=[sys.executable,'-m','uvicorn',module,'--host','127.0.0.1','--port',str(port)]
            if port==8011: args.append('--factory')
            processes.append(subprocess.Popen(args,env=env))
        with httpx.Client(timeout=90,trust_env=False) as c:
            for port,path in [(8011,'/.well-known/agent-card.json'),(8000,'/docs')]:
                for i in range(90):
                    try:
                        r=c.get(f'http://127.0.0.1:{port}'+path,headers={'Authorization':'Bearer '+env['SAARTHI_A2A_TOKEN']}); r.raise_for_status(); break
                    except httpx.HTTPError: time.sleep(1)
                else: raise RuntimeError('Service readiness failed')
            base='http://127.0.0.1:8000/api/evidence'; h={'Authorization':'Bearer '+env['SAARTHI_EVIDENCE_TOKEN']}
            assert c.post(base+'/ask',json={'question':'loan amount'}).status_code==401
            r=c.post(base+'/upload',headers=h,files={'file':('loan.txt',b'Working capital loan amount 25000.','text/plain')}); r.raise_for_status(); doc=r.json()['document']; print('UPLOAD OK',flush=True)
            for action in ('ask','delegate'):
                r=c.post(base+'/'+action,headers=h,json={'question':'loan amount'}); r.raise_for_status(); result=r.json(); assert any(e['document']==doc for e in result['evidence']); print(action,result['status'],flush=True)
                if action=='delegate': assert result['status']=='matching_evidence',result
            print('LIVE HTTP MCP A2A SMOKE PASSED',flush=True)
    finally:
        for p in reversed(processes): p.terminate()
        for p in processes: p.wait(timeout=20)
