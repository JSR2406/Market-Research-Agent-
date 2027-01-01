"""Optional browser-session capability, distinct from a public session ID."""
import hashlib
import hmac
import os
import re
import secrets
import time
from fastapi import Cookie, HTTPException

COOKIE_NAME = "__Host-saathi-session"
TTL_SECONDS = 7 * 24 * 60 * 60
_ID = re.compile(r"s2-[0-9a-f]{32}\Z")
_SIG = re.compile(r"[0-9a-f]{64}\Z")

def enabled() -> bool:
    return os.getenv("SAATHI_SESSION_CAPABILITY", "false").strip().lower() not in ("false", "0", "off")

def _key() -> bytes:
    key = os.getenv("SAATHI_SESSION_SIGNING_KEY", "")
    if len(key) < 43:
        raise HTTPException(status_code=503, detail="Private session access unavailable.")
    return key.encode("utf-8")

def _signature(payload: str) -> str:
    return hmac.new(_key(), ("saathi-session-v1:" + payload).encode("ascii"), hashlib.sha256).hexdigest()

def issue() -> tuple[str, str]:
    session_id = "s2-" + secrets.token_hex(16)
    payload = f"{session_id}.{int(time.time()) + TTL_SECONDS}"
    return session_id, f"{payload}.{_signature(payload)}"

def verified_session(cookie: str | None) -> str | None:
    _key()
    if not isinstance(cookie, str) or len(cookie) > 150:
        return None
    parts = cookie.split(".")
    if len(parts) != 3:
        return None
    session_id, expires, signature = parts
    if not _ID.fullmatch(session_id) or not expires.isascii() or not expires.isdecimal() or not _SIG.fullmatch(signature):
        return None
    now = int(time.time())
    if not now < int(expires) <= now + TTL_SECONDS:
        return None
    if not hmac.compare_digest(signature, _signature(f"{session_id}.{expires}")):
        return None
    return session_id

def authorize(session_id: str, cookie: str | None) -> None:
    # Never expose new capability IDs if someone turns capability mode off.
    if not enabled() and not (isinstance(session_id, str) and session_id.startswith('s2-')):
        return
    if not isinstance(session_id, str) or not _ID.fullmatch(session_id) or verified_session(cookie) != session_id:
        raise HTTPException(status_code=404, detail="Session not found or access expired.")

def require_session_access(session_id: str, capability: str | None = Cookie(None, alias=COOKIE_NAME)) -> None:
    authorize(session_id, capability)
