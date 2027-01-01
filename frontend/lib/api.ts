// Single source of truth for backend URLs.
// P0 fix: this logic was duplicated ×5 files with slightly different env vars
// (NEXT_PUBLIC_API_BASE vs NEXT_PUBLIC_BACKEND_URL), which could produce a
// split-brain where one component talked http:// and another https://.

const DEFAULT_BASE = "http://localhost:8000";
export const SESSION_CAPABILITY = process.env.NEXT_PUBLIC_SESSION_CAPABILITY === "true";

function resolveBase(): string {
  if (SESSION_CAPABILITY) return typeof window === 'undefined' ? '' : window.location.origin;
  const raw = (
    process.env.NEXT_PUBLIC_API_BASE ??
    process.env.NEXT_PUBLIC_BACKEND_URL ??
    DEFAULT_BASE
  ).trim();

  // On an HTTPS page, plain http:// requests are blocked (mixed content) —
  // upgrade automatically, exactly once, here.
  if (
    typeof window !== "undefined" &&
    window.location.protocol === "https:" &&
    raw.startsWith("http://")
  ) {
    return raw.replace("http://", "https://");
  }
  return raw;
}

/** REST base, e.g. `https://backend.example.com` (no trailing slash). */
export const API_BASE = resolveBase();

function resolveWs(): string {
  const fallback = `${API_BASE.replace(/^http/, "ws")}/ws/market`;
  const raw = ((SESSION_CAPABILITY ? fallback : process.env.NEXT_PUBLIC_WS_URL?.trim()) || fallback).replace(
    /\/+$/,
    ""
  );

  if (typeof window !== "undefined") {
    const isHttps = window.location.protocol === "https:";
    if (isHttps && raw.startsWith("ws://")) return raw.replace("ws://", "wss://");
    // Local dev over http:// against a wss:// endpoint fails too — downgrade.
    if (!isHttps && raw.startsWith("wss://")) return raw.replace("wss://", "ws://");
  }
  return raw;
}

/** Full WebSocket endpoint for the market research workflow. */
export const WS_URL = resolveWs();

/**
 * The site's own public URL, used only for canonical metadata (sitemap, robots).
 * Kept beside the API URLs so there is exactly one place that knows what domain
 * this app lives on — never derive it from `API_BASE`, which points at the
 * backend, not the site.
 */
export const SITE_URL =
  (process.env.NEXT_PUBLIC_SITE_URL?.trim() || "https://market-research-agent-neon.vercel.app").replace(
    /\/+$/,
    ""
  );

let sessionRequest: Promise<string> | null = null;
export function getBrowserSession(): Promise<string> {
  if (!sessionRequest) {
    sessionRequest = fetch(`${API_BASE}/api/session-access`, {
      method: "POST", credentials: "same-origin", cache: "no-store",
    }).then(async (res) => {
      if (!res.ok) throw new Error("Private session could not be opened. Check the secure connection.");
      const data = await res.json();
      if (typeof data.session_id !== "string" || !/^s2-[0-9a-f]{32}$/.test(data.session_id)) {
        throw new Error("Invalid private session response.");
      }
      try { window.localStorage.setItem("grameenai_session", data.session_id); } catch { /* optional metadata */ }
      return data.session_id;
    }).finally(() => { sessionRequest = null; });
  }
  return sessionRequest;
}
