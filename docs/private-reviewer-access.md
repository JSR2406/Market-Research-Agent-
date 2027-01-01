# Private reviewer access (P0 staging containment)

## Finding
Session ID validation prevents file-path traversal but is not authorization.
The frontend (useSession.ts) creates an ID in browser localStorage using a timestamp and Math.random. Routes for session history/export/delete, chat, ledger, tracker, and the market WebSocket trust an ID. Advisor-specific bearer auth does not associate these public workflows with an owner. CORS, origin checks and rate limiting are not identity controls. Do not expose these routes to real customer data.

## Private staging boundary
Set SAATHI_REVIEWER_PRIVATE=true and generate a random 32-byte URL-safe SAATHI_REVIEWER_KEY on the server. The key must be 43–128 URL-safe characters. Any enabled or malformed mode fails closed if the key is missing/invalid. The default remains false for development compatibility; it is NOT a secure production setting.

Deploy behind an independently authenticated, same-origin reverse proxy that protects both frontend and backend. Strip any inbound X-Saathi-Reviewer-Key from clients; inject the server-only key on every upstream HTTP request and WebSocket upgrade. Configure frontend API and WS base URLs to the proxy. Restrict direct upstream network access and require TLS. Never embed the key in Next.js NEXT_PUBLIC variables, client code, localStorage, query strings or logs. Reviewer mode does not allow unauthenticated CORS preflights; the same-origin proxy arrangement is required. Direct browser access to existing split public frontend/backend URLs is intentionally not compatible. Webhook and other integrations are also denied until safely routed through a separately authenticated entrypoint. Existing advisor bearer authorization remains distinct.

Only GET /health is exempt; all other routes are gated before route execution or WS acceptance. One authenticated reviewer may intentionally access both synthetic sessions; do not mistake this shared access boundary for tenant isolation. Use synthetic data only in reviewer staging.

## Before real customer use
Implement account identity, signed session issuance and explicit ownership keyed by authenticated subject; authorize every REST and WebSocket session access/mutation, including body/query IDs and approval gates, and preserve safe migration only after independently proving ownership. Do not claim legacy sessions by knowing the IDs. Add tenant-scoped persistence, transactional writes, session lifecycle controls, audit redaction, quota/rate caps, isolated worker limits, and adversarial identity tests. Enforce in deployment; do not release by turning reviewer mode off. Alternate processes (A2A/evidence service if deployed separately, LiveKit worker) require independent boundary verification.

Run: python -m unittest discover -s tests -p test_reviewer_private_gate.py (synthetic in-memory fixtures and installed FastAPI/Starlette TestClient; no external network).
