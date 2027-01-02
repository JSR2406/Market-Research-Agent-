"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, ArrowRight, AlertCircle, ShieldCheck, ArrowLeft } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import { advisorSignup, advisorLogin, getToken } from "@/lib/advisor";

export default function LoginPage() {
  const { t } = useI18n();
  const router = useRouter();
  const [mode, setMode] = useState<"login"|"signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const busy = useRef(false);
  useEffect(() => { if (getToken()) router.replace("/workspace"); }, [router]);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (busy.current) return;
    busy.current = true;
    setLoading(true); setError(""); setNotice("");
    try {
      if (mode === "signup") {
        await advisorSignup({ email, password, name, org_name: orgName || undefined });
        // Backend signup creates only an account, not a bearer session.
        setMode("login"); setPassword(""); setShowPassword(false);
        setNotice(t("workspace.signup.success"));
      } else {
        await advisorLogin({ email, password });
        router.replace("/workspace");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t("workspace.error"));
    } finally { busy.current = false; setLoading(false); }
  };
  return <main className="saathi-auth">
    <div className="saathi-auth-intro">
      <Link className="saathi-auth-back" href="/"><ArrowLeft size={17} aria-hidden="true" />{t("nav.home")}</Link>
      <div className="saathi-auth-mark"><svg viewBox="0 0 64 64" width="52" height="52" aria-hidden="true"><image href="/saathi-mark.svg" width="64" height="64"/></svg>{t("brand.name")}</div>
      <h2>{t("workspace.login.subtitle")}</h2>
      <p>{t("brand.tagline")}</p>
      <div className="saathi-auth-promise"><ShieldCheck size={22} aria-hidden="true"/><p>{t("workspace.disclaimer")}</p></div>
    </div>
    <div className="saathi-auth-card">
      <div className="saathi-auth-mode"><button type="button" aria-pressed={mode==="login"} disabled={loading} onClick={()=>{setMode("login");setError("");setNotice("");}}>{t("workspace.login")}</button><button type="button" aria-pressed={mode==="signup"} disabled={loading} onClick={()=>{setMode("signup");setError("");setNotice("");}}>{t("workspace.signup")}</button></div>
      <h1>{t(mode==="signup"?"workspace.signup.title":"workspace.login.title")}</h1>
      {error && <p role="alert" className="saathi-auth-error"><AlertCircle size={17} aria-hidden="true" />{error}</p>}
      {notice && <p role="status" className="saathi-auth-notice">{notice}</p>}
      <form onSubmit={submit} aria-busy={loading}>
        <label htmlFor="advisor-email">{t("workspace.email")}</label>
        <input id="advisor-email" type="email" autoComplete="email" maxLength={200} required value={email} onChange={e=>setEmail(e.target.value)} disabled={loading}/>
        <label htmlFor="advisor-pass">{t("workspace.password")}</label>
        <div className="saathi-password"><input id="advisor-pass" type={showPassword?"text":"password"} autoComplete={mode==="signup"?"new-password":"current-password"} minLength={mode==="signup"?8:undefined} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)} disabled={loading}/>
          <button type="button" disabled={loading} onClick={()=>setShowPassword(v=>!v)} aria-label={t(showPassword?"workspace.password.hide":"workspace.password.show")} aria-pressed={showPassword}>{showPassword?<EyeOff size={20}/>:<Eye size={20}/>}</button>
        </div>
        {mode==="signup"&&<>
          <label htmlFor="advisor-name">{t("workspace.name")}</label>
          <input id="advisor-name" autoComplete="name" maxLength={100} required value={name} onChange={e=>setName(e.target.value)} disabled={loading}/>
          <label htmlFor="advisor-org">{t("workspace.org_name")}</label>
          <input id="advisor-org" autoComplete="organization" maxLength={200} value={orgName} onChange={e=>setOrgName(e.target.value)} disabled={loading}/>
        </>}
        <button className="saathi-auth-submit" type="submit" disabled={loading}>{loading?t("workspace.loading"):t(mode==="signup"?"workspace.signup":"workspace.login")} <ArrowRight size={19} aria-hidden="true" /></button>
      </form>
      <p className="saathi-auth-legal"><Link href="/privacy">{t("footer.privacy")}</Link> · <Link href="/terms">{t("footer.terms")}</Link></p>
    </div>
  </main>;
}
