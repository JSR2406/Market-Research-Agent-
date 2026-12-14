"""
backend/api/schemas.py — shared pydantic models for the REST surface.

Every router imports its request/response models from here so the OpenAPI
schema, validation caps, and response shapes stay consistent in one place.
Response models are declared on the route (via ``response_model=...``) so
FastAPI validates/serializes what the frontend actually receives.
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from backend.core.voice_languages import VoiceLanguage

# Strict session-id allowlist (P0 path-traversal guard) — mirrors core.memory.
_SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{0,64}$"


# ── chat ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., max_length=4000)
    session_id: str = Field("", max_length=64, pattern=_SESSION_ID_PATTERN)
    topic: str = Field("", max_length=2000)
    lang: str = Field("auto", max_length=8)  # "auto" | "hi" | "en"
    profile: str = Field("", max_length=1500)
    voice: bool = False  # concise, lower-token replies for spoken turns
    voice_language: Optional[VoiceLanguage] = None
    # Structured Business Check-up answers {field_id: text}. This is the single
    # intake layer shared with the research run; normalize_intake() drops
    # unknown ids and caps every value before it reaches an agent.
    intake: Dict[str, str] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    reply: str
    session_id: str = ""
    history_count: int = 0


class ChatHistoryResponse(BaseModel):
    messages: List[Dict[str, Any]] = []


class ChatDeleteResponse(BaseModel):
    status: str
    session_id: str


# ── sessions (resume + history) ───────────────────────────────────────────────

class SessionResponse(BaseModel):
    session_id: str
    topic: str = ""
    final_report: str = ""
    simplified_report: str = ""
    updated_at: Optional[float] = None


class RunSummary(BaseModel):
    run_id: str
    created_at: float
    topic: str
    has_report: bool
    eligibility: Dict[str, Any] = {}
    loan_ready_score: Optional[int] = None
    # The scheme the user committed to at the gate (empty when the run never
    # passed through one) — shown on the history/dashboard list.
    scheme_choice: Dict[str, Any] = {}


class RunsListResponse(BaseModel):
    runs: List[RunSummary] = []
    # A run that parked at an approval gate has no report yet, so it is not in
    # ``runs``. This is how the dashboard can still say "one approval is waiting".
    pending_gate: Dict[str, Any] = {}


class RunDetailResponse(BaseModel):
    session_id: str
    run_id: str
    topic: str = ""
    final_report: str = ""
    simplified_report: str = ""
    eligibility: Dict[str, Any] = {}
    action_ledger: Dict[str, Any] = {}
    # The scheme the user chose at the gate — deterministic, user-authored.
    scheme_choice: Dict[str, Any] = {}
    # `plan` is the compiled step list (list[str]) in the run state, or a dict in
    # the advisory JSON — accept either so neither shape 500s the endpoint.
    plan: Any = {}
    plan_run: Dict[str, Any] = {}
    intake: Dict[str, str] = {}
    profile: str = ""
    sources: List[Dict[str, Any]] = []
    token_usage: Dict[str, Any] = {}
    engine: str = ""
    created_at: Optional[float] = None


class SessionFactsResponse(BaseModel):
    facts: Dict[str, Any] = {}
    intake: Dict[str, str] = {}


class SessionDeleteResponse(BaseModel):
    """GDPR right-to-delete result."""

    status: str
    session_id: str


class SessionGateResponse(BaseModel):
    """
    The approval gate stored for a session.

    A run that parked at the gate produced no report, so the gate is the only
    thing left to show — this is how the user finds it again after a reload
    and decides it.

    ``gate`` is the one the user has to act on (the most recent); ``gates``
    lists every gate this session has seen, so a run that already earned one
    approval can show what is still open.
    """

    session_id: str
    gate: Dict[str, Any] = {}
    gates: List[Dict[str, Any]] = []
    topic: str = ""
    intake: Dict[str, str] = {}


class SessionExportResponse(BaseModel):
    """A full, self-contained dump of one session the user owns."""

    session_id: str
    exported_at: float
    topic: str = ""
    run_count: int = 0
    runs: List[Dict[str, Any]] = []
    facts: Dict[str, Any] = {}
    intake: Dict[str, str] = {}
    chat: List[Dict[str, Any]] = []
    # Every approval the session has seen — including a still-pending one that
    # belongs to a run which never produced a report.
    gates: List[Dict[str, Any]] = []


# ── Eligibility + Action Ledger — deterministic, never LLM-generated ──────────


class EligibilityRequest(BaseModel):
    topic: str = Field("", max_length=2000)
    # Optional explicit loan amount; when absent the engine reads it from the
    # topic only if the message actually mentions borrowing.
    amount: Optional[int] = None
    lang: str = Field("en", max_length=8)  # "en" | "hi" — matches the site language
    intake: Dict[str, str] = Field(default_factory=dict)


class EligibilityResponse(BaseModel):
    business_class: str = ""
    business_label: str = ""
    signals: List[str] = []
    amount: Optional[int] = None
    families: List[Dict[str, Any]] = []
    # Scored, best-first list of the schemes that are actually open (WS-2).
    ranked: List[Dict[str, Any]] = []
    summary: str = ""
    coverage: Dict[str, Any] = {}
    next_probe: str = ""
    # Question wording in the requested language — response_model is strict, so
    # this field must be declared or FastAPI silently strips it.
    questions: Dict[str, str] = {}


class BenefitRequest(BaseModel):
    """Ask the deterministic calculator what a business could receive (WS-3)."""

    topic: str = Field("", max_length=2000)
    amount: Optional[int] = None
    # The user's own project cost, when they enter one. A subsidy is a
    # percentage of it; capped at ₹10 crore to reject nonsense input.
    project_cost: Optional[int] = Field(default=None, ge=1000, le=100_000_000)
    lang: str = Field("en", max_length=8)  # "en" | "hi"
    intake: Dict[str, str] = Field(default_factory=dict)


class BenefitResponse(BaseModel):
    """Computed benefit rows + headline totals + the mandatory disclaimer."""

    business_class: str = ""
    business_label: str = ""
    amount: Optional[int] = None
    project_cost: Optional[int] = None
    pmegp_sector: str = ""
    rows: List[Dict[str, Any]] = []
    headline: Dict[str, Any] = {}
    assumptions: List[str] = []
    disclaimer: str = ""


class DocumentRequest(BaseModel):
    """Ask for the per-scheme document checklist (WS-4)."""

    intake: Dict[str, str] = Field(default_factory=dict)
    topic: str = Field("", max_length=2000)
    scheme_ids: List[str] = Field(default_factory=list, max_length=25)
    lang: str = Field("en", max_length=8)  # "en" | "hi"


class DocumentPlanResponse(BaseModel):
    """Checklists grouped by issuer, plus the share/print text per scheme."""

    generated_on: str = ""
    checklists: List[Dict[str, Any]] = []
    default_note: str = ""
    disclaimer: str = ""


class DprRequest(BaseModel):
    """Ask for a bank-ready Detailed Project Report (WS-5)."""

    intake: Dict[str, str] = Field(default_factory=dict)
    topic: str = Field("", max_length=2000)
    scheme_id: str = Field("", max_length=64)
    project_cost: Optional[int] = Field(None, ge=1000, le=100_000_000)
    monthly_sales: Optional[int] = Field(None, ge=0, le=100_000_000)
    monthly_expenses: Optional[int] = Field(None, ge=0, le=100_000_000)
    session_id: str = Field("", max_length=64)
    lang: str = Field("en", max_length=8)  # "en" | "hi"


class DprJobResponse(BaseModel):
    """A generated report plus where to fetch its PDF."""

    job_id: str = ""
    status: str = "done"  # done | error
    progress: List[str] = []
    report: Optional[Dict[str, Any]] = None
    pdf_url: str = ""
    error: str = ""


class LedgerTickRequest(BaseModel):
    completed: List[str] = Field(default_factory=list, max_length=40)
    persist: bool = True


class LedgerResponse(BaseModel):
    session_id: str = ""
    score: int = 0
    points_earned: int = 0
    points_possible: int = 100
    reasons: List[str] = []
    next_action: Optional[Dict[str, Any]] = None
    blockers: List[Dict[str, Any]] = []
    actions: List[Dict[str, Any]] = []
    done_count: int = 0
    total_count: int = 0
    completed: List[str] = []


# ── voice ─────────────────────────────────────────────────────────────────────

class SpeakRequest(BaseModel):
    text: str = Field(..., max_length=5000)
    language_code: Optional[VoiceLanguage] = None


class TranscribeResponse(BaseModel):
    text: str = ""
    warning: Optional[str] = None


class LiveKitTokenRequest(BaseModel):
    topic: str = ""  # optional context — not stored, kept for future room scoping


class LiveKitTokenResponse(BaseModel):
    url: str
    token: str
    room: str
    identity: str


class VoiceStatusResponse(BaseModel):
    """Diagnostics for operators + the frontend voice privacy chip."""

    whisper_model: str = "tiny"
    stt_engines: Dict[str, bool] = {}
    tts_engines: Dict[str, bool] = {}
    stt_default: str = "none"  # elevenlabs | faster_whisper | speech_recognition | none
    tts_default: str = "none"  # elevenlabs | piper | huggingface | pyttsx3 | none
    piper_voices: Dict[str, str] = {}
    private_by_default: bool = True  # True when no API key → local/open-source engines only


# ── langchain / agentic diagnostics ───────────────────────────────────────────

class AgenticStatus(BaseModel):
    langchain_available: bool = False
    langgraph_available: bool = False
    engine: str = "native"
    nodes: List[Dict[str, Any]] = []
    edges: List[List[str]] = []
    tools: List[str] = []


class LangChainStatusResponse(BaseModel):
    available: bool = False
    provider_priority: List[str] = []
    model: str = ""
    tools: List[str] = []
    agentic: AgenticStatus = AgenticStatus()


class LangChainRunRequest(BaseModel):
    input: str = Field(..., min_length=1, max_length=4000)
    system_prompt: str = Field(
        default="You are a helpful business advisor for micro-entrepreneurs in India.",
        max_length=2000,
    )
    agent_hint: str = "default"
    temperature: float = 0.7
    max_tokens: int = 500


class LangChainRunResponse(BaseModel):
    reply: str
    via_langchain: bool = False


# ── health ────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    model: str


# ── analytics (WS-12) ───────────────────────────────────────────────────────

class AnalyticsEvent(BaseModel):
    """One allowlisted usage event. Property values are sanitised server-side."""

    name: str = Field(..., min_length=1, max_length=40)
    ts: Optional[float] = None
    props: Dict[str, Any] = {}


class AnalyticsBatchRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, max_length=64)
    events: List[AnalyticsEvent] = Field(default_factory=list, max_length=50)


class AnalyticsBatchResponse(BaseModel):
    accepted: int = 0
    rejected: int = 0


class AnalyticsFunnelStep(BaseModel):
    step: str
    count: int
    rate: float


class AnalyticsSummaryResponse(BaseModel):
    days: int = 7
    generated_at: str = ""
    total_events: int = 0
    unique_sessions: int = 0
    by_name: Dict[str, int] = {}
    funnel: List[AnalyticsFunnelStep] = []


# ── tracker / deadlines (WS-6) ────────────────────────────────────────────────

class TrackerApplication(BaseModel):
    """One scheme the user is applying for, with their own status and target date."""

    scheme_id: str = Field("", max_length=64)
    status: str = Field("planning", max_length=32)
    target_date: str = Field("", max_length=10)  # "YYYY-MM-DD" or empty
    notes: str = Field("", max_length=500)


class TrackerAlert(BaseModel):
    """Alert subscription. Consent is explicit and required (see validate_alert)."""

    channel: str = Field("", max_length=16)  # "" | whatsapp | email
    value: str = Field("", max_length=200)
    events: List[str] = Field(default_factory=list, max_length=8)
    consent: bool = False


class TrackerRequest(BaseModel):
    """Save a session's tracker: the applications, an optional alert, and intake."""

    applications: List[TrackerApplication] = Field(default_factory=list, max_length=50)
    alert: Optional[TrackerAlert] = None
    intake: Dict[str, str] = Field(default_factory=dict)
    topic: str = Field("", max_length=2000)
    lang: str = Field("en", max_length=8)


class TrackerStatusLabel(BaseModel):
    """One column of the board: the status id plus its localised label."""

    id: str
    label: str


class TrackerResponse(BaseModel):
    """The tracker state: applications, the deadline board and the alert preview."""

    session_id: str = ""
    applications: List[Dict[str, Any]] = []
    board: Dict[str, Any] = {}
    alerts: Dict[str, Any] = {}
    alert: Dict[str, Any] = {}
    statuses: List[TrackerStatusLabel] = []
    disclaimer: str = ""
    error: str = ""


class DeadlineListResponse(BaseModel):
    """Public deadline rows with their live state — no session needed."""

    deadlines: List[Dict[str, Any]] = []
    disclaimer: str = ""


# ── market data (WS-8) ────────────────────────────────────────────────────────

class MarketResponse(BaseModel):
    """One live-data lookup with its freshness metadata.

    ``as_of`` is the date the *data itself* refers to and ``lag_days`` is how far
    behind today it is, so a lagging feed is visible instead of being passed off
    as current. ``note`` is the localised one-line freshness statement.
    """

    dataset: str = ""
    key: str = ""
    available: bool = False
    live: bool = False
    stale: bool = False
    cached: bool = False
    as_of: Optional[str] = None
    as_of_known: bool = False
    fetched_at: Optional[str] = None
    lag_days: Optional[int] = None
    records: List[Dict[str, Any]] = []
    count: int = 0
    source_name: str = ""
    source_url: str = ""
    official_url: str = ""
    reason: str = ""
    note: str = ""
    error: str = ""
    disclaimer: str = ""


class MarketDatasetInfo(BaseModel):
    """Which feeds exist, whether each is configured, and what we hold for it."""

    id: str = ""
    configured: bool = False
    key_env: str = ""
    ttl_seconds: int = 0
    dated: bool = False
    source_name: str = ""
    source_url: str = ""
    official_url: str = ""
    cached_queries: int = 0
    last_fetched_at: str = ""


class MarketStatusResponse(BaseModel):
    """Diagnostics for the live-data feeds — cheap, no network, no secrets."""

    datasets: List[MarketDatasetInfo] = []
    disclaimer: str = ""
    server_time: str = ""


# ── advisor workspace (WS-11) ────────────────────────────────────────────────

_ADVISOR_ENGINE_VERSION = "elig-1.0.0"


class AdvisorSignupRequest(BaseModel):
    email: str = Field(..., max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    name: str = Field("", max_length=100)
    org_name: str = Field("", max_length=200)


class AdvisorSignupResponse(BaseModel):
    id: str
    email: str
    name: str
    locale: str


class AdvisorLoginRequest(BaseModel):
    email: str = Field(..., max_length=200)
    password: str = Field(..., max_length=128)


class AdvisorLoginResponse(BaseModel):
    id: str
    email: str
    name: str
    locale: str
    token: str = ""  # bearer token the client stores and sends as Authorization: Bearer


class AuthMeResponse(BaseModel):
    id: str
    email: str
    name: str
    org_name: str
    locale: str
    plan: str


class AdvisorUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    org_name: Optional[str] = Field(None, max_length=200)
    locale: Optional[str] = Field(None, max_length=8)


class ClientProfile(BaseModel):
    label: str = Field(..., max_length=200)
    sector: str = Field("", max_length=64)
    state: str = Field("", max_length=64)
    stage: str = Field("", max_length=32)  # idea | operating | expanding
    profile: Dict[str, str] = Field(default_factory=dict)


class ClientResponse(BaseModel):
    id: str
    label: str
    sector: Optional[str] = None
    state: Optional[str] = None
    stage: Optional[str] = None
    readiness: Optional[int] = None
    profile: Dict[str, Any] = {}
    # The best scheme of the client's latest deterministic match, cached on the
    # client so the dashboard can show it without loading every snapshot.
    # Empty until the advisor runs a match.
    top_scheme: Dict[str, Any] = {}
    created_at: float = 0.0
    updated_at: float = 0.0


class ClientListResponse(BaseModel):
    clients: List[ClientResponse] = []


class ClientUpdateRequest(BaseModel):
    label: Optional[str] = Field(None, max_length=200)
    sector: Optional[str] = Field(None, max_length=64)
    state: Optional[str] = Field(None, max_length=64)
    stage: Optional[str] = Field(None, max_length=32)
    profile: Optional[Dict[str, str]] = None


class MatchRequest(BaseModel):
    topic: str = Field("", max_length=2000)
    amount: Optional[int] = None
    lang: str = Field("en", max_length=8)
    intake: Dict[str, str] = Field(default_factory=dict)


class MatchResponse(BaseModel):
    client_id: str
    label: str
    readiness: Optional[int] = None
    business_class: str = ""
    business_label: str = ""
    ranked: List[Dict[str, Any]] = []
    snapshot_id: str = ""


class BulkMatchRequest(BaseModel):
    client_ids: List[str] = Field(default_factory=list, max_length=200)


class BulkMatchResponse(BaseModel):
    engine_version: str = _ADVISOR_ENGINE_VERSION
    results: List[Dict[str, Any]] = []


class NoteRequest(BaseModel):
    body: str = Field(..., max_length=4000)


class NoteResponse(BaseModel):
    id: str
    body: str
    created_at: float


class NoteListResponse(BaseModel):
    notes: List[NoteResponse] = []


class ReportRequest(BaseModel):
    kind: str = Field("combined", max_length=16)  # combined | single
    client_ids: List[str] = Field(default_factory=list, max_length=200)
    locale: str = Field("en", max_length=8)


class ReportResponse(BaseModel):
    id: str
    kind: str
    client_ids: List[str] = []
    locale: str = ""
    file_path: str = ""
    created_at: float = 0.0


class ReportListResponse(BaseModel):
    reports: List[ReportResponse] = []