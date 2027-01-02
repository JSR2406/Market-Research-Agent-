"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Mic, Square, Volume2 } from "lucide-react";
import { API_BASE } from "@/lib/api";
import { useI18n, sarvamLanguage } from "@/lib/i18n";

type Stage = "ready" | "permission" | "recording" | "transcribing" | "thinking" | "speaking" | "error";
const MAX_RECORD_MS = 20_000;
const MAX_AUDIO_BYTES = 5 * 1024 * 1024;
interface Props {
  onAsk: (text: string, signal: AbortSignal, language: string) => Promise<string | null>;
  disabled?: boolean;
}

export default function LiveAdvisorPanel({ onAsk, disabled = false }: Props) {
  const { t, locale } = useI18n();
  const language = sarvamLanguage(locale);
  const [stage, setStage] = useState<Stage>("ready");
  const [error, setError] = useState("");
  const [audioUrl, setAudioUrl] = useState("");
  const [partial, setPartial] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const requestRef = useRef<AbortController | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const urlRef = useRef("");
  const busy = useRef(false);

  const clearTimer = useCallback(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = null;
  }, []);

  const releaseMic = useCallback(() => {
    streamRef.current?.getTracks().forEach(track => track.stop());
    streamRef.current = null;
  }, []);

  const clearAudio = useCallback(() => {
    audioRef.current?.pause();
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    urlRef.current = "";
  }, []);

  useEffect(() => () => {
    requestRef.current?.abort();
    requestRef.current = null;
    clearTimer();
    const recorder = recorderRef.current;
    if (recorder) {
      recorder.onstop = null;
      recorder.ondataavailable = null;
      recorder.onerror = null;
      if (recorder.state !== "inactive") recorder.stop();
    }
    releaseMic();
    clearAudio();
    busy.current = false;
  }, [clearTimer, releaseMic, clearAudio]);

  useEffect(() => {
    // Browsers may block autoplay; the visible audio player always allows replay.
    if (audioUrl) void audioRef.current?.play().catch(() => {});
  }, [audioUrl]);

  const stop = useCallback(() => {
    clearTimer();
    const recorder = recorderRef.current;
    if (recorder?.state === "recording") recorder.stop();
    releaseMic();
  }, [clearTimer, releaseMic]);

  const processTurn = async (blob: Blob, controller: AbortController, chosenLanguage: string) => {
    const { signal } = controller;
    try {
      if (!blob.size || blob.size > MAX_AUDIO_BYTES) throw new Error("audio_size");
      setStage("transcribing");
      const form = new FormData();
      const extension = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
      form.append("file", blob, `voice.${extension}`);
      form.append("language_code", chosenLanguage);
      const transcription = await fetch(`${API_BASE}/api/voice/transcribe`, { method: "POST", body: form, signal });
      if (!transcription.ok) throw new Error("transcription_failed");
      const body = await transcription.json();
      const text = typeof body.text === "string" ? body.text.trim() : "";
      if (!text) throw new Error("no_speech");
      if (signal.aborted) return;
      setStage("thinking");
      const reply = await onAsk(text, signal, chosenLanguage);
      if (!reply || signal.aborted) throw new Error("advisor_failed");
      setStage("speaking");
      // Sarvam's REST endpoint accepts up to 2,500 characters. The full answer
      // remains in the shared chat; the audio player announces the first part.
      const speakable = reply.replace(/https?:\/\/[^\s)]+/g, "").replace(/Source:\s*(?=\n|$)/gi, "").trim();
      const spoken = speakable.slice(0, 2500);
      setPartial(speakable.length > spoken.length);
      const synthesis = await fetch(`${API_BASE}/api/voice/speak`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: spoken, language_code: chosenLanguage }),
        signal,
      });
      if (!synthesis.ok || !synthesis.headers.get("content-type")?.startsWith("audio/")) throw new Error("synthesis_failed");
      const audio = await synthesis.blob();
      if (signal.aborted || !audio.size) throw new Error("synthesis_failed");
      clearAudio();
      urlRef.current = URL.createObjectURL(audio);
      setAudioUrl(urlRef.current);
      setStage("ready");
    } catch (e) {
      if (requestRef.current !== controller) return;
      const noSpeech = e instanceof Error && e.message === "no_speech";
      setError(t(noSpeech ? "live.noSpeech" : "live.error"));
      setStage("error");
    } finally {
      if (requestRef.current === controller) {
        clearTimer();
        requestRef.current = null;
        busy.current = false;
      }
    }
  };

  const start = async () => {
    if (busy.current || disabled) return;
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError(t("live.unsupported"));
      setStage("error");
      return;
    }
    busy.current = true;
    const controller = new AbortController();
    requestRef.current = controller;
    setError("");
    setPartial(false);
    clearAudio();
    setAudioUrl("");
    setStage("permission");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (requestRef.current !== controller) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      streamRef.current = stream;
      const mime = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"].find(type => MediaRecorder.isTypeSupported(type));
      const recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      recorderRef.current = recorder;
      const chunks: Blob[] = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => {
        clearTimer();
        recorder.onstop = null;
        releaseMic();
        recorderRef.current = null;
        requestRef.current = null;
        busy.current = false;
        setError(t("live.error"));
        setStage("error");
      };
      recorder.onstop = () => {
        releaseMic();
        clearTimer();
        recorderRef.current = null;
        if (requestRef.current !== controller) return;
        timerRef.current = setTimeout(() => controller.abort(), 120_000);
        void processTurn(new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type || "audio/webm" }), controller, language);
      };
      recorder.start();
      setStage("recording");
      timerRef.current = setTimeout(stop, MAX_RECORD_MS);
    } catch {
      if (requestRef.current !== controller) return;
      clearTimer();
      releaseMic();
      requestRef.current = null;
      busy.current = false;
      setError(t("live.micError"));
      setStage("error");
    }
  };

  const recording = stage === "recording";
  const idle = stage === "ready" || stage === "error";
  const stageLabel = recording ? t("live.recording") : idle ? t("live.sub") : t(`live.stage.${stage}`);

  return (
    <section aria-label={t("live.title")} style={{ marginTop: 16, padding: 16, border: "1px solid rgba(139,92,246,0.25)", borderRadius: 16, background: "rgba(139,92,246,0.05)" }}>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
        <Volume2 size={24} aria-hidden="true" color="var(--accent)" />
        <div style={{ flex: 1, minWidth: 180 }}>
          <strong>{t("live.title")}</strong>
          <span style={{ marginLeft: 8, fontSize: "0.7rem", color: "var(--accent)" }}>Sarvam AI</span>
          <div role="status" aria-live="polite" style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>{stageLabel}</div>
        </div>
        <button type="button" onClick={recording ? stop : start} disabled={!recording && (!idle || disabled)} aria-pressed={recording}
          style={{ display: "inline-flex", alignItems: "center", gap: 8, padding: "10px 16px", border: 0, borderRadius: 12, color: "#fff", background: recording ? "#be123c" : "#7c3aed", opacity: !recording && (!idle || disabled) ? 0.5 : 1 }}>
          {recording ? <Square size={16} /> : <Mic size={16} />}
          {recording ? t("live.stopAsk") : t("live.start")}
        </button>
      </div>
      <p style={{ fontSize: "0.72rem", marginTop: 10, color: "var(--text-muted)" }}>{t("live.hint")}</p>
      {error && <p role="alert" style={{ fontSize: "0.8rem", marginTop: 8, color: "var(--error)" }}>{error}</p>}
      {partial && <p style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{t("live.partial")}</p>}
      {audioUrl && <audio ref={audioRef} controls src={audioUrl} aria-label={t("live.playReply")} style={{ width: "100%", marginTop: 10 }} />}
    </section>
  );
}
