"""Optional single-reviewer access boundary for private staging.

Never a replacement for end-user identity or per-session ownership.
An authenticated reverse proxy injects the secret header server-side.
"""
import hmac
import os
import re

_HEADER = b"x-saathi-reviewer-key"
_KEY_RE = re.compile(r"[a-zA-Z0-9_-]{43,128}\Z")


class ReviewerPrivateGate:
    """Pure ASGI gate: runs before HTTP route handlers or WebSocket acceptance."""

    def __init__(self, app):
        self.app = app
        mode = os.getenv("SAATHI_REVIEWER_PRIVATE", "false").strip().lower()
        # Unrecognized configuration must not open a previously private instance.
        self.enabled = mode not in ("false", "0", "off")
        key = os.getenv("SAATHI_REVIEWER_KEY", "")
        self.key = key.encode("ascii") if _KEY_RE.fullmatch(key) else None

    async def __call__(self, scope, receive, send):
        kind = scope.get("type")
        if not self.enabled or kind not in ("http", "websocket"):
            return await self.app(scope, receive, send)

        # Health is the only unauthenticated data-free endpoint.
        if kind == "http" and scope.get("method") == "GET" and scope.get("path") == "/health":
            return await self.app(scope, receive, send)

        headers = scope.get("headers", ())
        values = [value for name, value in headers if name.lower() == _HEADER]
        allowed = (
            self.key is not None
            and len(values) == 1
            and hmac.compare_digest(values[0], self.key)
        )
        if not allowed:
            if kind == "websocket":
                await send({"type": "websocket.close", "code": 1008, "reason": "Access denied"})
            else:
                status = 503 if self.key is None else 401
                await send({
                    "type": "http.response.start",
                    "status": status,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"cache-control", b"no-store"),
                    ],
                })
                await send({"type": "http.response.body", "body": b'{"detail":"Private reviewer access required."}'})
            return

        # Strip internal credentials before the app, observability and handlers.
        inner_scope = dict(scope)
        inner_scope["headers"] = [(name, value) for name, value in headers if name.lower() != _HEADER]
        await self.app(inner_scope, receive, send)
