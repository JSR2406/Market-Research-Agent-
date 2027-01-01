"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import dynamic from "next/dynamic";
import TopicInput from "@/components/TopicInput";
import AgentTimeline, { type TraceNode } from "@/components/AgentTimeline";
import AdvisoryCard from "@/components/AdvisoryCard";
import GateCard, { type GatePayload } from "@/components/GateCard";
import Usps from "@/components/Usps";
import StartupQuiz, { type ProfileInit } from "@/components/StartupQuiz";
import { SiteHeader } from "@/components/SiteHeader";
import SessionHistory from "@/components/SessionHistory";
const CashflowSimulator = dynamic(() => import("@/components/CashflowSimulator"), { ssr: false });
const MarketCheck = dynamic(() => import("@/components/MarketCheck"), { ssr: false });
import { useI18n } from "@/lib/i18n";
import { migrateIntake } from "@/lib/intake";
import { track } from "@/lib/analytics";
import { motion, AnimatePresence } from "framer-motion";
import Link from "next/link";
import { AlertTriangle, MessageSquare, X } from "lucide-react";
import { API_BASE, WS_URL, SESSION_CAPABILITY, getBrowserSession } from "@/lib/api";

const WS_RECONNECT_DELAY_MS = 1500;
const WS_MAX_RETRIES = 3;
const SESSION_KEY = "grameenai_session";
const PROFILE_KEY = "grameenai_profile";

export default function ResearchPage() {
  const { t, backendLang } = useI18n();
  const wsRef = useRef<WebSocket | null>(null);
  const retriesRef = useRef(0);
  // Mirror of `isRunning` for use inside the WebSocket `onclose` closure —
  // the closure captures the value at connect time and would otherwise go stale.
  const isRunningRef = useRef(false);
  // Always-current translator for code that lives in a long-lived closure.
  const tRef = useRef(t);
  useEffect(() => {
    tRef.current = t;
  }, [t]);
  const pendingStartRef = useRef<{
    topic: string;
    maxSteps: number;
    sessionId: string;
    profile: string;
    intake: ProfileInit;
  } | null>(null);

  const [isRunning, setIsRunning] = useState(false);
  const [nodes, setNodes] = useState<TraceNode[]>([]);
  const [planSteps, setPlanSteps] = useState<string[]>([]);
  const [engine, setEngine] = useState("");
  const [finalReport, setFinalReport] = useState<string | null>(null);
  const [simplifiedReport, setSimplifiedReport] = useState<string>("");
  const [currentTopic, setCurrentTopic] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [mounted, setMounted] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const [profile, setProfile] = useState<ProfileInit>({});
  const [resumeNote, setResumeNote] = useState("");
  // The approval gate: off by default, on when the user asks to see the plan.
  const [gatesOn, setGatesOn] = useState(true);
  const [gate, setGate] = useState<GatePayload | null>(null);
  // A decision is in flight — the card's buttons lock until the server answers.
  const [gateBusy, setGateBusy] = useState(false);
  // The run parked without an answer; the gate can still be decided later.
  const [gateParked, setGateParked] = useState(false);
  // Bumped when a run finishes, so the Session History section refetches and
  // the just-saved run appears in real time.
  const [historyTick, setHistoryTick] = useState(0);

  useEffect(() => {
    isRunningRef.current = isRunning;
  }, [isRunning]);

  useEffect(() => {
    setMounted(true);
    // Stable per-browser session: ties the chat memory and the advisory run
    // together so follow-up questions remember this research session.
    if (SESSION_CAPABILITY) {
      getBrowserSession().then(setSessionId).catch(() => setErrorMessage('Private session unavailable. Reload over the secure connection.'));
    } else try {
      const existing = window.localStorage.getItem(SESSION_KEY);
      if (existing) {
        setSessionId(existing);
      } else {
        const id = `s-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
        window.localStorage.setItem(SESSION_KEY, id);
        setSessionId(id);
      }
    } catch {
      // localStorage unavailable (private mode) — chat degrades to stateless.
    }

    // Restore the optional Business Check-up answers. migrateIntake() also
    // upgrades the older chip-code format written by previous versions.
    try {
      const savedProfile = window.localStorage.getItem(PROFILE_KEY);
      if (savedProfile) {
        const parsed = migrateIntake(JSON.parse(savedProfile));
        if (parsed && Object.keys(parsed).length) setProfile(parsed);
      }
    } catch {
      /* noop */
    }
  }, []);

  // Resume the saved advisory for this browser session, if any.
  useEffect(() => {
    if (!sessionId) return;
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}`);
        if (!res.ok) return;
        const body = await res.json();
        if (cancelled || !body?.final_report) return;
        setFinalReport(body.final_report as string);
        setSimplifiedReport(((body.simplified_report as string) ?? "").trim());
        setCurrentTopic((body.topic as string) ?? "");
        // Read through the ref so a language switch does not re-fetch the
        // session just to re-word this note.
        setResumeNote(tRef.current("misc.resumeNote"));
      } catch {
        /* backend offline — nothing to resume */
      }

      // A run that parked at the approval gate left the gate behind. Find it
      // so the user can decide it after a reload — the decision is stored on
      // the server, so nothing is lost by closing the tab.
      try {
        const res = await fetch(`${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}/gate`);
        if (!res.ok) return;
        const body = await res.json();
        if (cancelled) return;
        // A gated run can hit more than one gate; the one still waiting is
        // the one the user has to act on.
        const gates = (body?.gates ?? []).filter(
          (g: { gate_id?: string; status?: string }) => g?.gate_id && g?.status === "pending"
        );
        const waiting = gates.length ? gates[gates.length - 1] : body?.gate;
        if (!waiting?.gate_id) return;
        if (waiting.status !== "pending") return;
        setGate(waiting as GatePayload);
        setGateParked(true);
      } catch {
        /* no parked gate */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  const changeProfile = useCallback((next: ProfileInit) => {
    setProfile(next);
    try {
      window.localStorage.setItem(PROFILE_KEY, JSON.stringify(next));
    } catch {
      /* noop */
    }
  }, []);

  const handleMessage = useCallback((data: Record<string, unknown>) => {
    // The WS handler is registered once per connection, so it would otherwise
    // keep translating through a stale `t` after a language switch. A ref
    // always holds the current translator without forcing a reconnect.
    const translate = tRef.current;
    setErrorMessage("");
    switch (data.type) {
      case "status":
        setStatusMessage(data.message as string);
        break;
      case "graph":
        setEngine((data.engine as string) ?? "");
        break;
      case "plan":
        setPlanSteps((data.plan as string[]) ?? []);
        setStatusMessage("");
        break;
      case "node_start":
        setNodes((prev) => [
          ...prev,
          {
            id: (data.index as number) ?? Date.now(),
            node: data.node as string,
            label: (data.label as string) ?? (data.node as string),
            icon: (data.icon as string) ?? "",
            iteration: (data.iteration as number) ?? 0,
            status: "running",
            thoughts: [],
            tools: [],
            reflections: [],
          },
        ]);
        setStatusMessage(translate("timeline.running", { label: (data.label as string) ?? (data.node as string) }));
        break;
      case "node_end":
        setNodes((prev) =>
          prev.map((n) =>
            n.status === "running"
              ? {
                  ...n,
                  status: "done",
                  summary: (data.summary as string) ?? "",
                  output: data.output as string | undefined,
                  ok: data.ok as boolean | undefined,
                }
              : n
          )
        );
        setStatusMessage("");
        break;
      case "thought": {
        const text = (data.text as string) ?? "";
        if (!text) break;
        setNodes((prev) =>
          prev.map((n) =>
            n.status === "running" && n.node === data.node
              ? { ...n, thoughts: [...n.thoughts, text] }
              : n
          )
        );
        break;
      }
      case "tool_call": {
        const tool = (data.tool as string) ?? "";
        setNodes((prev) =>
          prev.map((n) =>
            n.status === "running" && n.node === data.node
              ? { ...n, tools: [...n.tools, { tool, input: (data.input as string) ?? "" }] }
              : n
          )
        );
        break;
      }
      case "tool_result": {
        const tool = (data.tool as string) ?? "";
        const summary = (data.summary as string) ?? "";
        const ok = data.ok as boolean;
        setNodes((prev) =>
          prev.map((n) => {
            if (n.status !== "running" || n.node !== data.node) return n;
            const idx = [...n.tools].reverse().findIndex((t) => t.tool === tool && t.summary === undefined);
            if (idx === -1) return n;
            const target = n.tools.length - 1 - idx;
            return {
              ...n,
              tools: n.tools.map((t, i) => (i === target ? { ...t, summary, ok } : t)),
            };
          })
        );
        break;
      }
      case "reflection": {
        setNodes((prev) =>
          prev.map((n) =>
            n.status === "running" && n.node === data.node
              ? {
                  ...n,
                  reflections: [
                    ...n.reflections,
                    { text: (data.text as string) ?? "", action: (data.action as string) ?? "" },
                  ],
                }
              : n
          )
        );
        break;
      }
      case "gate_pending": {
        const payload = (data.gate ?? null) as GatePayload | null;
        if (!payload) break;
        setGate(payload);
        setGateBusy(false);
        setGateParked(false);
        // The run is waiting for the user, not broken.
        setIsRunning(true);
        setStatusMessage(translate("gate.waiting"));
        break;
      }
      case "gate_decided": {
        const payload = (data.gate ?? null) as GatePayload | null;
        if (payload) setGate({ ...payload });
        setGateBusy(false);
        setGateParked(false);
        break;
      }
      case "gate_paused": {
        const payload = (data.gate ?? null) as GatePayload | null;
        if (payload) setGate({ ...payload });
        setGateBusy(false);
        // Pending = nobody answered (the run parked, the plan is saved).
        // Rejected = the user said no — the run ended on purpose.
        const status = String(data.status ?? payload?.status ?? "pending");
        setGateParked(status === "pending");
        setIsRunning(false);
        setNodes((prev) => prev.map((n) => (n.status === "running" ? { ...n, status: "done" } : n)));
        setStatusMessage(
          status === "rejected" ? translate("gate.rejected") : translate("gate.parked")
        );
        break;
      }
      case "done":
        setFinalReport(data.final_report as string);
        setSimplifiedReport(((data.simplified_report as string) ?? "").trim());
        setIsRunning(false);
        setStatusMessage(translate("timeline.complete"));
        setHistoryTick((v) => v + 1);
        retriesRef.current = 0;
        track("research_done", { engine: String(data.engine ?? "") });
        break;
      case "cancelled":
        setIsRunning(false);
        setNodes((prev) => prev.map((n) => (n.status === "running" ? { ...n, status: "done" } : n)));
        setStatusMessage(translate("timeline.cancelled"));
        retriesRef.current = 0;
        track("research_cancel");
        break;
      case "error":
        setIsRunning(false);
        setNodes((prev) => prev.map((n) => (n.status === "running" ? { ...n, status: "done", ok: false } : n)));
        setErrorMessage(data.message as string);
        setStatusMessage("");
        retriesRef.current = 0;
        break;
    }
    // `t` is read via tRef inside — the WS handler must not change identity on
    // a language switch, or every live connection would be torn down.
  }, []);

  // ── WebSocket with reconnect ───────────────────────────────────
  const connectWs = useCallback(
    (onOpenCallback?: (ws: WebSocket) => void) => {
      if (
        wsRef.current?.readyState === WebSocket.OPEN ||
        wsRef.current?.readyState === WebSocket.CONNECTING
      ) {
        if (onOpenCallback && wsRef.current.readyState === WebSocket.OPEN) {
          onOpenCallback(wsRef.current);
        }
        return;
      }

      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        retriesRef.current = 0;
        if (onOpenCallback) onOpenCallback(ws);
      };

      ws.onerror = () => {
        // onclose fires after onerror — let onclose handle retry
      };

      ws.onmessage = (e) => {
        try {
          handleMessage(JSON.parse(e.data));
        } catch (err) {
          console.error("WS parse error:", err);
        }
      };

      ws.onclose = (ev) => {
        // Unexpected close while running — attempt reconnect.
        // Read the live value via ref; the captured `isRunning` state is stale.
        const running = isRunningRef.current;
        if (running && retriesRef.current < WS_MAX_RETRIES && !ev.wasClean) {
          retriesRef.current += 1;
          setStatusMessage(
            tRef.current("timeline.retry", { n: retriesRef.current, max: WS_MAX_RETRIES })
          );
          setTimeout(() => {
            connectWs();
          }, WS_RECONNECT_DELAY_MS * retriesRef.current);
        } else if (running) {
          setIsRunning(false);
          setErrorMessage(tRef.current("timeline.lost"));
          setStatusMessage("");
        }
      };
    },
    [handleMessage]
  );

  const handleStart = async (topic: string, maxSteps: number) => {
    if (SESSION_CAPABILITY && !sessionId) {
      setErrorMessage('Private session unavailable. Reload over the secure connection.');
      return;
    }
    setIsRunning(true);
    setNodes([]);
    setPlanSteps([]);
    setEngine("");
    setFinalReport(null);
    setSimplifiedReport("");
    setCurrentTopic(topic);
    setResumeNote("");
    setStatusMessage(t("timeline.connecting"));
    setErrorMessage("");
    // A new run means a new gate — the old decision must not carry over.
    setGate(null);
    setGateBusy(false);
    setGateParked(false);
    retriesRef.current = 0;
    track("research_start", { count: maxSteps });

    // The Business Check-up answers travel as STRUCTURED data ({field_id: text}).
    // The backend owns the canonical snippet from them — it is folded into the
    // run topic, injected into synthesis and persisted for the advisor chat, so
    // every surface reads the same intake. No extra LLM calls.
    const payload = {
      type: "start",
      topic,
      max_steps: maxSteps,
      session_id: sessionId,
      intake: profile,
      // The advisory is written in the language the site is set to, so the
      // report matches the interface instead of arriving in English only.
      lang: backendLang,
      // Opt in to the approval gate: the plan is shown before anything runs.
      gates: gatesOn,
    };

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(payload));
      return;
    }

    pendingStartRef.current = { topic, maxSteps, sessionId, profile: "", intake: profile };
    connectWs((ws) => {
      const pending = pendingStartRef.current;
      if (pending) {
        ws.send(
          JSON.stringify({
            type: "start",
            topic: pending.topic,
            max_steps: pending.maxSteps,
            session_id: pending.sessionId,
            intake: pending.intake,
            lang: backendLang,
            gates: gatesOn,
          })
        );
        pendingStartRef.current = null;
      }
    });

    // Timeout fallback if connection never opens
    setTimeout(() => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setStatusMessage("");
        setErrorMessage(
          t("timeline.offline")
        );
        setIsRunning(false);
      }
    }, 8000);
  };

  const handleCancel = () => {
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "cancel" }));
    }
    setIsRunning(false);
    setStatusMessage("");
  };

  /**
   * Send the user's decision on the approval gate.
   *
   * The decision is a fact about the user's business, not a UI state: the
   * server records it on the session, so it survives a reload and a parked
   * run can be resumed from it. At a choice gate the decision also carries
   * *what* the user picked — the server only accepts a value the gate itself
   * offered, so the report is built around the scheme the user chose.
   */
  const sendGateDecision = useCallback(
    (decision: "approve" | "reject", note: string, selection?: string) => {
      if (!gate) return;
      const ws = wsRef.current;
      if (ws?.readyState !== WebSocket.OPEN) {
        setErrorMessage(tRef.current("timeline.offline"));
        return;
      }
      setGateBusy(true);
      ws.send(
        JSON.stringify({
          type: "gate_decision",
          session_id: sessionId,
          gate_id: gate.gate_id,
          decision,
          note: note.slice(0, 500),
          ...(selection ? { selection } : {}),
        })
      );
    },
    [gate, sessionId]
  );

  useEffect(() => () => { wsRef.current?.close(); }, []);

  if (!mounted) {
    return <div style={{ minHeight: "100vh" }} suppressHydrationWarning />;
  }

  return (
    <>
      <SiteHeader />
      <main
        suppressHydrationWarning
        className="page-shell"
        style={{
          minHeight: "100vh",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
        }}
      >
      {/* Hero heading */}
      <motion.div
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        style={{ textAlign: "center", marginBottom: "32px" }}
      >
        <h2
          style={{
            fontSize: "clamp(0.68rem, 2.5vw, 0.78rem)",
            fontWeight: 600,
            color: "var(--accent)",
            textTransform: "uppercase",
            letterSpacing: "0.1em",
            marginBottom: "10px",
            paddingInline: "8px",
          }}
        >
          {t("hero.kicker")}
        </h2>
        <p
          style={{
            fontSize: "clamp(1.65rem, 7vw, 2.2rem)",
            fontWeight: 800,
            color: "var(--text-primary)",
            letterSpacing: "-0.03em",
            lineHeight: 1.2,
            background:
              "linear-gradient(135deg, var(--text-primary) 40%, var(--accent))",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
          }}
        >
          {t("brand.name")}
        </p>
        <p
          style={{
            marginTop: "8px",
            fontSize: "0.92rem",
            color: "var(--text-muted)",
            maxWidth: "520px",
            margin: "8px auto 0",
          }}
        >
          {t("hero.sub")}
        </p>
      </motion.div>

      {/* Business Check-up — optional quick questions that sharpen the first report */}
      <StartupQuiz value={profile} onChange={changeProfile} />

      {/* Main input */}
      <div style={{ width: "100%", maxWidth: "760px" }}>
        <TopicInput
          onStart={handleStart}
          onCancel={handleCancel}
          isRunning={isRunning}
          gatesOn={gatesOn}
          onGatesChange={setGatesOn}
        />
      </div>

      {/* Approval gate — the run stops here until the user says yes */}
      <AnimatePresence>
        {gate && (
          <div style={{ width: "100%", maxWidth: "760px", marginTop: "16px" }}>
            <GateCard
              key={gate.gate_id}
              gate={gate}
              onDecide={sendGateDecision}
              busy={gateBusy}
              parked={gateParked}
            />
          </div>
        )}
      </AnimatePresence>

      {/* Error banner */}
      <AnimatePresence>
        {errorMessage && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            style={{
              marginTop: "16px",
              width: "100%",
              maxWidth: "760px",
              display: "flex",
              alignItems: "center",
              gap: "10px",
              padding: "14px 18px",
              background: "rgba(248,113,113,0.08)",
              border: "1px solid rgba(248,113,113,0.25)",
              borderRadius: "var(--radius-md)",
            }}
          >
            <AlertTriangle
              size={16}
              color="var(--error)"
              style={{ flexShrink: 0 }}
            />
            <span style={{ fontSize: "0.86rem", color: "var(--error)" }}>
              {errorMessage}
            </span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Why Saathi — what makes this different from a generic chatbot */}
      <Usps />

      {/* Agent trace */}
      <AgentTimeline
        nodes={nodes}
        planSteps={planSteps}
        engine={engine}
        statusMessage={statusMessage}
        isRunning={isRunning}
      />

      {/* Resume banner */}
      <AnimatePresence>
        {resumeNote && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            style={{
              marginTop: "16px", width: "100%", maxWidth: "760px",
              display: "flex", alignItems: "center", gap: "10px",
              padding: "12px 18px",
              background: "rgba(251,146,60,0.08)",
              border: "1px solid rgba(251,146,60,0.25)",
              borderRadius: "var(--radius-md)",
            }}
          >
            <span style={{ fontSize: "0.82rem", color: "var(--warn)", flex: 1 }}>{resumeNote}</span>
            <button
              type="button"
              aria-label={t("misc.dismissResume")}
              onClick={() => setResumeNote("")}
              style={{ border: "none", background: "transparent", color: "var(--text-muted)", cursor: "pointer", display: "flex" }}
            >
              <X size={14} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Report */}
      <AnimatePresence>
        {finalReport && (
          <AdvisoryCard
            report={finalReport}
            topic={currentTopic}
            simplified={simplifiedReport}
            sessionId={sessionId}
          />
        )}
      </AnimatePresence>

      {/* Session History — every run in this session, stored and shown live */}
      {sessionId && (
        <SessionHistory
          sessionId={sessionId}
          runningTopic={isRunning ? currentTopic : ""}
          refreshKey={historyTick}
          showViewAll
          onDeleted={() => {
            setFinalReport(null);
            setSimplifiedReport("");
            setResumeNote("");
          }}
        />
      )}

      {/* Cash-flow simulator — self-serve financial viz, runs locally */}
      <CashflowSimulator />

      {/* Live market check — published prices with the date they belong to */}
      <MarketCheck />

      {/* The advisor chat and the live voice advisor now live on their own page,
          so this page stays focused on producing the report. */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        style={{
          marginTop: "32px",
          marginBottom: "64px",
          width: "100%",
          maxWidth: "760px",
          padding: "20px clamp(16px, 5vw, 24px)",
          background: "rgba(45,212,191,0.05)",
          border: "1px solid rgba(45,212,191,0.22)",
          borderRadius: "var(--radius-xl)",
          display: "flex",
          alignItems: "center",
          gap: "16px",
        }}
      >
        <div
          aria-hidden="true"
          style={{
            width: "44px",
            height: "44px",
            borderRadius: "22px",
            background: "linear-gradient(135deg, var(--accent), #9b87f5)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            flexShrink: 0,
          }}
        >
          <MessageSquare size={22} color="#fff" />
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <p style={{ fontSize: "0.92rem", fontWeight: 600, color: "var(--text-primary)" }}>
            {t("advisor.title")}
          </p>
          <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{t("advisor.subtitle")}</p>
        </div>
        <Link
          href="/advisor"
          style={{
            padding: "10px 20px",
            borderRadius: "var(--radius-md)",
            background: "linear-gradient(135deg, var(--accent), var(--accent-dim))",
            color: "#fff",
            textDecoration: "none",
            fontWeight: 700,
            fontSize: "0.84rem",
            flexShrink: 0,
          }}
        >
          {t("nav.advisor")}
        </Link>
      </motion.div>
    </main>
    </>
  );
}
