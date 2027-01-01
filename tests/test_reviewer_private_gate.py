"""Synthetic ASGI contracts; run offline, no real sessions/providers."""
import asyncio
import json
import unittest
from unittest.mock import patch
from backend.core.reviewer_gate import ReviewerPrivateGate

KEY = "synthetic_review_key_for_test_only_1783204hz"
SESSIONS = ("session-alpha", "session-beta")


class FixtureApp:
    def __init__(self):
        self.data = {sid: {"report": sid} for sid in SESSIONS}
        self.calls = []

    async def __call__(self, scope, receive, send):
        self.calls.append(scope)
        assert not any(k == b"x-saathi-reviewer-key" for k, _ in scope["headers"])
        if scope["type"] == "websocket":
            await send({"type":"websocket.accept"})
            return
        sid = scope["path"].rsplit("/", 1)[-1]
        if scope["method"] == "DELETE":
            self.data.pop(sid, None)
        body = json.dumps(self.data.get(sid, {})).encode()
        await send({"type":"http.response.start","status":200,"headers":[]})
        await send({"type":"http.response.body","body":body})


def gate(fixture, mode="true", key=KEY):
    with patch.dict("os.environ", {"SAATHI_REVIEWER_PRIVATE": mode, "SAATHI_REVIEWER_KEY": key}):
        return ReviewerPrivateGate(fixture)


def request(app, path, method="GET", values=(), kind="http"):
    messages = []
    scope = {"type":kind, "path":path, "method":method,
             "headers":[(b"x-saathi-reviewer-key", value.encode()) for value in values],
             "query_string":f"key={KEY}".encode()}
    async def send(message):
        messages.append(message)
    async def receive():
        raise AssertionError("fixture should never need to read body")
    asyncio.run(app(scope, receive, send))
    return messages[0]


class ReviewerGateTests(unittest.TestCase):
    def test_two_session_reads_and_mutations_denied_without_valid_header(self):
        fixture = FixtureApp()
        app = gate(fixture)
        for sid in SESSIONS:
            for method in ("GET", "POST", "DELETE"):
                for values in ((), ("wrong",), (KEY, KEY)):
                    result = request(app, "/api/sessions/" + sid, method, values)
                    self.assertEqual(result["status"], 401)
        self.assertEqual(set(fixture.data), set(SESSIONS))
        self.assertEqual(fixture.calls, [])

    def test_authorized_private_reviewer_can_read_and_mutate(self):
        fixture = FixtureApp()
        app = gate(fixture)
        for sid in SESSIONS:
            self.assertEqual(request(app, "/api/sessions/" + sid, values=(KEY,))["status"], 200)
        self.assertEqual(request(app, "/api/sessions/session-alpha", "DELETE", (KEY,))["status"], 200)
        self.assertEqual(set(fixture.data), {"session-beta"})

    def test_fail_closed_on_missing_weak_or_invalid_configuration(self):
        fixture = FixtureApp()
        for key in ("", "weak", "a"*42):
            app = gate(fixture, key=key)
            self.assertEqual(request(app, "/api/sessions/session-beta", values=(key,))["status"], 503)
        self.assertEqual(request(gate(fixture, mode="typo"), "/api/sessions/session-alpha")["status"], 401)
        self.assertEqual(fixture.calls, [])

    def test_websocket_denials_before_acceptance(self):
        fixture = FixtureApp()
        app = gate(fixture)
        for values in ((), ("wrong",), (KEY, KEY)):
            self.assertEqual(request(app, "/ws/market", values=values, kind="websocket")["type"], "websocket.close")
        self.assertEqual(fixture.calls, [])
        self.assertEqual(request(app, "/ws/market", values=(KEY,), kind="websocket")["type"], "websocket.accept")

    def test_access_gate_covers_alternate_session_paths_and_new_api_routes(self):
        fixture = FixtureApp()
        app = gate(fixture)
        for path in ("/api/chat/history", "/api/chat", "/api/ledger/session-alpha",
                     "/api/tracker/session-beta", "/api/sessions/session-alpha/export",
                     "/api/sessions/session-beta/gate", "/api/whatsapp/webhook",
                     "/api/new-route", "/docs", "/openapi.json"):
            self.assertEqual(request(app,path)["status"],401)
        self.assertEqual(fixture.calls, [])

    def test_only_health_get_exempt_and_disabled_mode_unchanged(self):
        fixture = FixtureApp()
        self.assertEqual(request(gate(fixture), "/health")["status"], 200)
        self.assertEqual(request(gate(fixture), "/health", "POST")["status"], 401)
        self.assertEqual(request(gate(fixture), "/api/sessions/session-alpha", "OPTIONS")["status"], 401)
        self.assertEqual(request(gate(fixture, mode="false"), "/api/sessions/session-alpha")["status"], 200)


class FastAPIIntegrationTests(unittest.TestCase):
    def test_middleware_precedes_real_fastapi_http_and_websocket_handlers(self):
        from fastapi import FastAPI, WebSocket, Request
        from starlette.testclient import TestClient
        from starlette.websockets import WebSocketDisconnect

        app = FastAPI()
        records = {sid: {"report": sid} for sid in SESSIONS}

        @app.get("/api/sessions/{sid}")
        async def read(sid: str, request: Request):
            self.assertNotIn("x-saathi-reviewer-key", request.headers)
            return records[sid]

        @app.delete("/api/sessions/{sid}")
        async def delete(sid: str):
            records.pop(sid)
            return {"deleted": True}

        @app.websocket("/ws/market")
        async def ws(websocket: WebSocket):
            await websocket.accept()
            await websocket.send_text("accepted")
            await websocket.close()

        app.add_middleware(ReviewerPrivateGate)
        header = {"X-Saathi-Reviewer-Key": KEY}
        with patch.dict("os.environ", {"SAATHI_REVIEWER_PRIVATE":"true", "SAATHI_REVIEWER_KEY":KEY}):
            with TestClient(app) as client:
                for sid in SESSIONS:
                    path = "/api/sessions/" + sid
                    self.assertEqual(client.get(path).status_code, 401)
                    self.assertEqual(client.delete(path, headers={"X-Saathi-Reviewer-Key":"wrong"}).status_code, 401)
                    self.assertEqual(client.get(path, headers=header).json(), records[sid])
                with self.assertRaises(WebSocketDisconnect):
                    with client.websocket_connect("/ws/market"):
                        pass
                with client.websocket_connect("/ws/market", headers=header) as connection:
                    self.assertEqual(connection.receive_text(), "accepted")
        self.assertEqual(set(records), set(SESSIONS))


if __name__ == "__main__":
    unittest.main()
