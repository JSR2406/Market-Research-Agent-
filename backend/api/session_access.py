from fastapi import APIRouter, Cookie, HTTPException, Response
from backend.core.session_capability import COOKIE_NAME, TTL_SECONDS, enabled, issue, verified_session

router = APIRouter(prefix="/api/session-access", tags=["session access"])

@router.post("")
def browser_session(response: Response, capability: str | None = Cookie(None, alias=COOKIE_NAME)):
    if not enabled():
        raise HTTPException(status_code=404, detail="Private session access is not enabled.")
    session_id = verified_session(capability)
    if not session_id:
        session_id, capability = issue()
        response.set_cookie(COOKIE_NAME, capability, max_age=TTL_SECONDS, path="/",
                            secure=True, httponly=True, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return {"session_id": session_id}
