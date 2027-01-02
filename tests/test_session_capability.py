"""Offline contracts over real API routers with isolated synthetic files."""
import time
import secrets
from unittest.mock import patch
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from backend.core import session_capability as cap
from backend.core import memory, tracker
from backend.api import session_access, sessions, ledger, chat, dpr, analytics, ws_market
from backend.api import tracker as tracker_api

@pytest.fixture
def fixture(monkeypatch, tmp_path):
    monkeypatch.setenv("SAATHI_SESSION_CAPABILITY", "true")
    monkeypatch.setenv("SAATHI_SESSION_SIGNING_KEY", secrets.token_urlsafe(48))
    monkeypatch.setattr(memory, "SESSIONS_DIR", tmp_path)
    monkeypatch.setattr(tracker, "SESSIONS_DIR", tmp_path)
    dpr._JOBS.clear()
    app=FastAPI()
    for module in (session_access, sessions, ledger, chat, tracker_api, dpr, analytics, ws_market):
        app.include_router(module.router)
    a=TestClient(app, base_url="https://testserver")
    b=TestClient(app, base_url="https://testserver")
    no=TestClient(app, base_url="https://testserver")
    aid=a.post("/api/session-access").json()["session_id"]
    bid=b.post("/api/session-access").json()["session_id"]
    memory.save_session(aid,"synthetic topic A",{"final_report":"fixture advisory A"})
    memory.save_session(bid,"synthetic topic B",{"final_report":"fixture advisory B"})
    memory.save_chat_message(aid,"user","fixture A")
    memory.save_chat_message(bid,"user","fixture B")
    dpr._JOBS["fixture-job"]={"created_at":time.time(),"session_id":aid,"pdf":b"fixture PDF","report":{"meta":{}}}
    yield a,b,no,aid,bid
    dpr._JOBS.clear()


def test_server_minted_capability_not_id_or_legacy_claim(fixture):
    a,b,no,aid,bid=fixture
    assert aid != bid
    assert a.post("/api/session-access").json()["session_id"] == aid
    assert no.get(f"/api/chat/history?session_id={aid}").status_code == 404
    assert a.get("/api/chat/history?session_id=legacy-id").status_code == 404
    no.cookies.set(cap.COOKIE_NAME,aid)
    assert no.get(f"/api/chat/history?session_id={aid}").status_code == 404
    assert a.get(f"/api/chat/history?session_id={aid}").status_code==200
    assert b.get(f"/api/chat/history?session_id={bid}").status_code==200
    assert a.get(f"/api/chat/history?session_id={bid}").status_code==404


def test_all_stateful_rest_paths_deny_cross_session_before_side_effect(fixture):
    a,b,no,aid,bid=fixture
    for endpoint in ("", "/runs", "/runs/fake", "/gate", "/facts", "/export"):
        assert a.get(f"/api/sessions/{bid}{endpoint}").status_code == 404
    for path in (f"/api/sessions/{bid}", f"/api/chat/{bid}"):
        assert a.delete(path).status_code==404
    assert a.get(f"/api/ledger/{bid}").status_code==404
    assert a.post(f"/api/ledger/{bid}",json={"completed":[]}).status_code == 404
    assert a.get(f"/api/tracker/{bid}").status_code==404
    assert a.post(f"/api/tracker/{bid}",json={}).status_code == 404
    assert a.get("/api/dpr/fixture-job/pdf").status_code==200
    assert b.get("/api/dpr/fixture-job").status_code==404
    assert b.get("/api/dpr/fixture-job/pdf").status_code==404
    with patch.object(chat,"chat_agent") as agent:
        assert a.post("/api/chat",json={"message":"fixture","session_id":bid}).status_code==404
        agent.assert_not_called()
    assert a.post("/api/dpr",json={"session_id":bid}).status_code == 404
    assert memory.load_chat_history(bid)[0]["content"]=="fixture B"
    assert a.get(f"/api/sessions/{aid}/export").status_code==200
    assert a.delete(f"/api/sessions/{aid}").status_code==200
    assert b.get(f"/api/sessions/{bid}").status_code==200


def test_websocket_requires_capability_and_never_executes_cross_session(fixture):
    a,b,no,aid,bid=fixture
    with pytest.raises(WebSocketDisconnect):
        with no.websocket_connect("wss://testserver/ws/market"):
            pass
    with patch.object(ws_market,"run_research_workflow") as run:
        with a.websocket_connect("wss://testserver/ws/market") as ws:
            for msg_type in ("start","gate_decision","export_session","delete_session"):
                ws.send_json({"type":msg_type,"session_id":bid,"topic":"fixture"})
                assert ws.receive_json()["message"]=="Session access denied."
            ws.send_json({"type":"export_session","session_id":aid})
            assert ws.receive_json()["type"]=="session_export"
            run.assert_not_called()
        assert memory.load_chat_history(bid)[0]["content"]=="fixture B"


def test_new_capability_ids_never_downgrade_to_public_access(fixture, monkeypatch):
    a,b,no,aid,bid=fixture
    monkeypatch.setenv("SAATHI_SESSION_CAPABILITY","false")
    assert no.get(f"/api/chat/history?session_id={aid}").status_code==404
    assert a.get(f"/api/chat/history?session_id={aid}").status_code==200
    assert no.get("/api/chat/history?session_id=legacy-id").status_code==200


def test_missing_key_fails_closed_and_cookie_flags(fixture, monkeypatch):
    a,b,no,aid,bid=fixture
    fresh=TestClient(a.app,base_url="https://testserver")
    response=fresh.post("/api/session-access")
    cookie=response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    monkeypatch.setenv("SAATHI_SESSION_SIGNING_KEY","")
    assert fresh.post("/api/session-access").status_code==503
    assert a.get(f"/api/chat/history?session_id={aid}").status_code==503


def test_voice_failure_preserves_capability_boundary_and_does_not_append(fixture):
    from unittest.mock import AsyncMock
    a,b,no,aid,bid=fixture
    before=memory.load_chat_history(aid)
    with patch.object(chat,'chat_agent',new_callable=AsyncMock,
                      side_effect=chat.VoiceAdvisorUnavailable('synthetic failure')) as agent:
        unauthorized=a.post('/api/chat',json={'message':'fixture','voice':True,'session_id':bid})
        assert unauthorized.status_code==404
        agent.assert_not_called()
        failed=a.post('/api/chat',json={'message':'fixture','voice':True,'session_id':aid})
        assert failed.status_code==503
        agent.assert_awaited_once()
    assert memory.load_chat_history(aid)==before
