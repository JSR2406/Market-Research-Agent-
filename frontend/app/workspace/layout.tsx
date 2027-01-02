"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useI18n, LOCALES, type Locale } from "@/lib/i18n";
import { getToken, advisorLogout, clearToken } from "@/lib/advisor";
import { Layout, LogOut, Users, FileText, Settings } from "lucide-react";

const NAV = [
  { href: "/workspace", label: "workspace.dashboard", icon: Layout },
  { href: "/workspace/clients", label: "workspace.clients", icon: Users },
  { href: "/workspace/reports", label: "workspace.reports", icon: FileText },
  { href: "/workspace/settings", label: "workspace.settings", icon: Settings },
];
export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  const { t, locale, setLocale } = useI18n();
  const router = useRouter();
  const pathname = usePathname();
  const [token, setTokenState] = useState<string | null>(null);
  const [checkedPath, setCheckedPath] = useState("");
  const [loggingOut,setLoggingOut]=useState(false);
  useEffect(() => {
    // Re-read after new login/signup navigation. A persisted layout retained the
    // previous null token and previously redirected valid sign-ins back to login.
    const current = getToken();
    setTokenState(current); setCheckedPath(pathname);
    if (!current && pathname !== "/workspace/login") router.replace("/workspace/login");
  }, [pathname, router]);
  if (pathname === "/workspace/login") return children;
  if (checkedPath !== pathname || !token) return <p role="status" className="saathi-workspace-loading">{t("workspace.loading")}</p>;
  const logout=async()=>{
    if(loggingOut)return;
    setLoggingOut(true);
    try { await advisorLogout(); }
    catch { clearToken(); router.replace("/workspace/login"); }
    finally { setTokenState(null); setLoggingOut(false); }
  };
  return <div className="saathi-workspace">
    <aside className="saathi-workspace-nav">
      <Link className="saathi-workspace-brand" href="/"><svg viewBox="0 0 64 64" width="36" height="36" aria-hidden="true"><image href="/saathi-mark.svg" width="64" height="64" /></svg><span>{t("brand.name")}</span></Link>
      <nav aria-label={t("nav.aria")}>
        {NAV.map(({href,label,icon:Icon}) => {
          const active=href==="/workspace"?pathname===href:pathname===href||pathname.startsWith(href+"/");
          return <Link key={href} href={href} aria-current={active?"page":undefined}><Icon size={17} aria-hidden="true"/>{t(label)}</Link>;
        })}
      </nav>
      <button type="button" disabled={loggingOut} onClick={()=>void logout()}><LogOut size={17} aria-hidden="true"/>{t("workspace.logout")}</button>
    </aside>
    <main className="saathi-workspace-main">
      <header className="saathi-workspace-top"><span>{t("workspace.free_plan")}</span><label>{t("workspace.locale")} <select value={locale} onChange={e=>setLocale(e.target.value as Locale)}>{LOCALES.map(l=><option key={l.code} value={l.code} lang={l.code}>{l.native}</option>)}</select></label></header>
      <div className="saathi-workspace-content">{children}</div>
    </main>
  </div>;
}
