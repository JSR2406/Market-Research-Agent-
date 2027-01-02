"use client";

import Link from "next/link";
import { ArrowRight, ArrowUpRight, BarChart3, FileCheck2, Landmark, Lightbulb, MessageCircle, ShieldCheck, Store, ClipboardList, BookOpenCheck } from "lucide-react";
import { SiteHeader } from "@/components/SiteHeader";
import { useI18n } from "@/lib/i18n";

const TOOLS = [
  { href: "/research", icon: BarChart3, title: "landing.features.2.title", desc: "landing.features.2.desc", label: "nav.research" },
  { href: "/advisor", icon: MessageCircle, title: "landing.features.1.title", desc: "landing.features.1.desc", label: "nav.advisor" },
  { href: "/schemes", icon: Landmark, title: "landing.features.3.title", desc: "landing.features.3.desc", label: "nav.schemes" },
  { href: "/tracker", icon: FileCheck2, title: "landing.features.4.title", desc: "landing.features.4.desc", label: "nav.tracker" },
] as const;

const STEPS = [
  { icon: Store, title: "landing.step.1" },
  { icon: ClipboardList, title: "landing.step.2" },
  { icon: BookOpenCheck, title: "landing.step.3" },
] as const;

export default function LandingPage() {
  const { t } = useI18n();
  return (
    <>
      <SiteHeader />
      <main className="saathi-landing" id="main-content">
        <section className="saathi-hero">
          <div className="saathi-hero-copy">
            <div className="saathi-eyebrow"><span aria-hidden="true" />{t("landing.hero.badge")}</div>
            <h1>{t("landing.hero.title")}</h1>
            <p>{t("landing.hero.subtitle")}</p>
            <div className="saathi-actions">
              <Link href="/research" className="saathi-button saathi-button-primary">{t("landing.hero.cta")} <ArrowRight size={20} aria-hidden="true" /></Link>
              <Link href="/schemes" className="saathi-button saathi-button-secondary">{t("landing.hero.ctaSecondary")}</Link>
            </div>
            <div className="saathi-trust"><ShieldCheck size={18} aria-hidden="true" />{t("landing.hero.trust")}</div>
          </div>
          <div className="saathi-hero-visual">
            <div className="saathi-store-art" aria-hidden="true">
              <svg viewBox="0 0 464 350" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="240" cy="166" r="142" fill="#e8d7b4" />
                <circle cx="358" cy="66" r="21" fill="#d6a65b"/>
                <path d="M38 301H423" stroke="#193843" strokeWidth="2" strokeLinecap="round"/>
                <path d="M83 300V148H326V300" fill="#fff7e5" stroke="#17343c" strokeWidth="3"/>
                <path d="M83 148H326L304 115H105L83 148Z" fill="#17343c"/>
                <path d="M72 151H337L327 195Q306 211 285 195Q264 211 242 195Q220 211 199 195Q178 211 157 195Q136 211 115 195Q94 211 82 195Z" fill="#d98746" stroke="#183741" strokeWidth="2"/>
                <path d="M111 152H153L157 194Q136 210 115 194Z M196 152H239L242 194Q220 210 199 194Z M281 152H324L327 194Q306 210 285 194Z" fill="#f6e6bd"/>
                <rect x="105" y="218" width="93" height="60" rx="4" fill="#5c8d82" stroke="#17343c" strokeWidth="3"/>
                <path d="M151 219V277M106 247H197" stroke="#17343c" strokeWidth="2"/>
                <rect x="222" y="211" width="68" height="89" rx="4" fill="#d9a95f" stroke="#17343c" strokeWidth="3"/>
                <circle cx="279" cy="257" r="3" fill="#17343c"/>
                <path d="M345 300V257M345 270Q326 267 328 249Q344 250 345 270M345 281Q368 278 368 258Q348 261 345 281" stroke="#436d63" strokeWidth="3" strokeLinecap="round"/>
                <rect x="336" y="285" width="19" height="15" rx="3" fill="#ba8051"/>
                <g className="saathi-sign"><rect x="127" y="123" width="155" height="20" rx="3" fill="#faf3df"/><path d="M144 133H211M222 133H265" stroke="#193843" strokeWidth="3" strokeLinecap="round"/></g>
                <path d="M343 120L371 91L386 104L409 78" stroke="#39776a" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
                <path d="M396 78H409V91" stroke="#39776a" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
            <div className="saathi-workflow-preview">
              <div className="saathi-preview-top"><span>{t("landing.preview.label")}</span><Lightbulb size={18} aria-hidden="true" /></div>
              <h2>{t("landing.preview.title")}</h2>
              <ol>
                {STEPS.map(({ icon: Icon, title }, i) => <li key={title}><span className="saathi-step-number"><Icon size={18} aria-hidden="true"/></span><span>{t(title)}</span><small>0{i + 1}</small></li>)}
              </ol>
              <span className="saathi-preview-note">{t("landing.preview.note")}</span>
            </div>
          </div>
        </section>
        <section className="saathi-tools" aria-labelledby="tools-heading">
          <div className="saathi-section-intro">
            <div className="saathi-eyebrow"><span aria-hidden="true" />{t("landing.tools.kicker")}</div>
            <h2 id="tools-heading">{t("landing.features.title")}</h2>
            <p>{t("landing.features.subtitle")}</p>
          </div>
          <div className="saathi-tool-list">
            {TOOLS.map(({href, icon: Icon, title, desc, label}, i) => (
              <Link href={href} key={href}>
                <div className="saathi-tool-icon"><Icon size={25} aria-hidden="true" /></div>
                <div><small>0{i + 1} / {t(label)}</small><h3>{t(title)}</h3><p>{t(desc)}</p></div>
                <ArrowUpRight size={23} aria-hidden="true" className="saathi-tool-arrow" />
              </Link>
            ))}
          </div>
        </section>
        <section className="saathi-final-cta">
          <ShieldCheck size={36} aria-hidden="true" />
          <div><h2>{t("landing.cta.title")}</h2><p>{t("landing.cta.subtitle")}</p></div>
          <Link href="/research" className="saathi-button saathi-button-primary">{t("landing.cta.button")}<ArrowRight size={20} aria-hidden="true" /></Link>
        </section>
        <div className="saathi-privacy-note"><Link href="/privacy">{t("landing.features.6.title")} <ArrowUpRight size={15} aria-hidden="true"/></Link><Link href="/disclaimer">{t("footer.disclaimer")} <ArrowUpRight size={15} aria-hidden="true"/></Link><Link href="/workspace/login">{t("workspace.login.title")} <ArrowUpRight size={15} aria-hidden="true"/></Link></div>
      </main>
    </>
  );
}
