"use client";
import { Languages } from "lucide-react";
import { LOCALES, useI18n, type Locale } from "@/lib/i18n";

export default function LanguageSwitcher({ compact = false }: { compact?: boolean }) {
  const { locale, setLocale, t, translationStatus } = useI18n();
  return (
    <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 5, marginBottom: compact ? 0 : 18 }}>
      <Languages size={16} aria-hidden="true" />
      <select aria-label="Project language" title={t("misc.langAria")} value={locale}
        onChange={event => setLocale(event.target.value as Locale)}
        style={{ maxWidth: 145, padding: "6px 9px", borderRadius: 12, background: "var(--bg-surface)", color: "var(--text-primary)", border: "1px solid var(--border)", font: "inherit", fontSize: "0.78rem" }}>
        {LOCALES.map(l => <option key={l.code} value={l.code} lang={l.code}>{l.native}</option>)}
      </select>
      {translationStatus !== "ready" && <small role="status" title="Some content may remain in English until regional translations are available" style={{ color: "var(--text-muted)" }}>{translationStatus === "loading" ? "Translating…" : "Partial translation"}</small>}
    </div>
  );
}
