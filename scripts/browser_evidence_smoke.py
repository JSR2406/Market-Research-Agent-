"""Local browser smoke using temporary evidence and credentials."""
import os, secrets, tempfile, subprocess, time, socket
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
for port in (3000,8000,8011):
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1",port))==0: raise RuntimeError("Required port occupied: "+str(port))
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,SAARTHI_EVIDENCE_TOKEN=secrets.token_hex(32),SAARTHI_A2A_TOKEN=secrets.token_hex(32),SAARTHI_EVIDENCE_DB=str(Path(tmp)/"db"),SAARTHI_ENABLE_LOCAL_GROUNDING="1",SAARTHI_ENABLE_CREW="1",LLM_PROVIDER_PRIORITY="ollama")
    env.pop("SAARTHI_EMBEDDING_MODEL_DIR",None)
    processes=[]
    try:
        for module,port in [("backend.a2a_server:create_app",8011),("backend.main:app",8000)]:
            args=[str(root/".venv/Scripts/python.exe"),"-m","uvicorn",module,"--host","127.0.0.1","--port",str(port)]
            if port==8011: args.append("--factory")
            processes.append(subprocess.Popen(args,cwd=root,env=env))
        processes.append(subprocess.Popen(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","3000"],cwd=root/"frontend",env=env))
        for url in ("http://127.0.0.1:8000/docs","http://127.0.0.1:3000/evidence"):
            for _ in range(90):
                try:
                    with urlopen(url,timeout=2): break
                except OSError: time.sleep(1)
            else: raise RuntimeError("Readiness failed")
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="msedge",headless=True)
            page=browser.new_page()
            page.goto("http://localhost:3000/evidence")
            page.get_by_label("Workspace access token").fill(env["SAARTHI_EVIDENCE_TOKEN"])
            page.locator("input[type=file]").set_input_files({"name":"sample.txt","mimeType":"text/plain","buffer":b"The working capital loan amount is 25000 rupees."})
            page.get_by_role("button",name="Upload document").click()
            expect(page.get_by_role("status")).to_contain_text("Indexed",timeout=30000)
            page.get_by_label("Question").fill("What is the working capital loan amount?")
            for button,status in [("Find evidence","evidence_found"),("Verify with local AI","quoted_evidence"),("Cross-check with agents","matching_evidence"),("Request advisory","unverified_advisory")]:
                page.get_by_role("button",name=button,exact=True).click()
                expect(page.get_by_role("status")).to_have_text(status,timeout=240000)
                print(button+" PASSED",flush=True)
            browser.close()
        print("BROWSER SMOKE PASSED",flush=True)
    finally:
        for p in reversed(processes): p.terminate()
        for p in processes: p.wait(timeout=20)
