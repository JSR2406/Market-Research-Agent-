"use client";

import { useEffect, useState } from "react";
import { MapPin } from "lucide-react";
import { API_BASE } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { matchArea, inferBusiness, areas, areaSettings, osmLinks, marketPlan, parseNearby, parsePublicMapLink, type AreaSetting, type Business, type Goal, type Nearby } from "@/lib/localMarket";

const businesses = ["food", "retail", "service", "farm", "other"] as const;
const goals = ["customers", "location", "supplies"] as const;
const radiusOptions = [500, 1000, 2000];
const field = "mt-1 w-full rounded-lg border border-[var(--border-bright)] bg-[var(--bg-surface)] p-2.5";
const control = "inline-flex items-center rounded-lg border border-[var(--accent)] px-3 py-2 text-sm text-[var(--text-primary)] disabled:opacity-50";

export default function LocalMarket({ profile }: { profile: Record<string, string> }) {
  const { t } = useI18n();
  const suggested = matchArea(profile.location);
  const [selected, setSelected] = useState<string | null>(null);
  const [businessChoice, setBusiness] = useState<Business | null>(null);
  const [setting, setSetting] = useState<AreaSetting>("unknown");
  const [goal, setGoal] = useState<Goal>("customers");
  const [areaName, setAreaName] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [mapLink, setMapLink] = useState("");
  const [badLink, setBadLink] = useState(false);
  const [radius, setRadius] = useState(1000);
  const [provider, setProvider] = useState<"checking" | "enabled" | "unavailable">("checking");
  const [map, setMap] = useState("");
  const [result, setResult] = useState<{ key: string; data?: Nearby } | null>(null);
  const [busy, setBusy] = useState(false);
  const areaId = selected ?? suggested?.id ?? "";
  const area = areas.find((a) => a.id === areaId);
  const business = businessChoice ?? inferBusiness(profile.business, profile.offering);
  const x = area?.lat ?? (lat.trim() ? Number(lat) : NaN);
  const y = area?.lon ?? (lon.trim() ? Number(lon) : NaN);
  const links = areaId ? osmLinks(x, y, radius) : null;
  const label = area?.label ?? (areaName.trim() || (areaId ? t("local.custom") : ""));
  const { category, checks } = marketPlan(business, goal, setting);
  const key = JSON.stringify([links?.lat, links?.lon, category, radius, goal]);
  const nearby = result?.key === key ? result : null;

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);
    let active = true;
    fetch(API_BASE + "/api/local-market/status", { signal: controller.signal })
      .then(r => r.ok ? r.json() : null)
      .then(r => { if (active) setProvider(r?.nearby_enabled === true ? "enabled" : "unavailable"); })
      .catch(() => { if (active) setProvider("unavailable"); })
      .finally(() => clearTimeout(timer));
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, []);

  async function lookup() {
    if (!links || !category || busy || provider !== "enabled") return;
    setBusy(true);
    setResult(null);
    try {
      const r = await fetch(API_BASE + "/api/local-market/nearby", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ latitude: links.lat, longitude: links.lon, category, radius }),
        signal: AbortSignal.timeout(12_000),
      });
      if (!r.ok) throw new Error("nearby unavailable");
      const data = parseNearby(await r.json());
      if (!data) throw new Error("invalid nearby response");
      setResult({ key, data });
    } catch {
      setResult({ key });
    } finally {
      setBusy(false);
    }
  }

  function useMapLink() {
    const location = parsePublicMapLink(mapLink);
    setBadLink(!location);
    if (location) {
      setLat(String(location.lat));
      setLon(String(location.lon));
      setMapLink("");
    }
  }

  return (
    <section id="local-market" aria-labelledby="local-market-title"
      className="my-5 w-full max-w-[760px] scroll-mt-20 rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
      <h2 id="local-market-title" className="flex items-center gap-2 text-xl font-bold">
        <MapPin size={21} aria-hidden /> {t("local.title")}
      </h2>
      <p className="mt-2 text-sm">{t("local.intro")}</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <label>{t("local.area")}
          <select className={field} value={areaId} onChange={e => setSelected(e.target.value)}>
            <option value="">{t("local.choose")}</option>
            {areas.map(a => <option key={a.id} value={a.id}>{a.label}</option>)}
            <option value="custom">{t("local.custom")}</option>
          </select>
        </label>
        <label>{t("local.business")}
          <select className={field} value={business} onChange={e => setBusiness(e.target.value as Business)}>
            {businesses.map(b => <option key={b} value={b}>{t("local.business." + b)}</option>)}
          </select>
        </label>
        <label>{t("local.goal")}
          <select className={field} value={goal} onChange={e => setGoal(e.target.value as Goal)}>
            {goals.map(g => <option key={g} value={g}>{t("local.goal." + g)}</option>)}
          </select>
        </label>
        <label>{t("local.setting")}
          <select className={field} value={setting} onChange={e => setSetting(e.target.value as AreaSetting)}>
            {areaSettings.map(s => <option key={s} value={s}>{t("local.setting." + s)}</option>)}
          </select>
        </label>
        <label>{t("local.radius")}
          <select className={field} value={radius} onChange={e => setRadius(Number(e.target.value))}>
            {radiusOptions.map(r => <option key={r} value={r}>{(r / 1000).toLocaleString()} km</option>)}
          </select>
        </label>
      </div>
      {area && <p className="mt-2 text-xs">{t("local.center")}</p>}
      {areaId === "custom" && <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <label className="sm:col-span-2">{t("local.areaName")}
          <input className={field} maxLength={70} value={areaName} onChange={e => setAreaName(e.target.value)} />
        </label>
        <label>{t("local.lat")}
          <input className={field} type="number" step="any" min={-85} max={85} value={lat} onChange={e => setLat(e.target.value)} />
        </label>
        <label>{t("local.lon")}
          <input className={field} type="number" step="any" min={-180} max={180} value={lon} onChange={e => setLon(e.target.value)} />
        </label>
        <p className="text-xs sm:col-span-2">{t("local.coords")}</p>
        <label className="sm:col-span-2">{t("local.linkLabel")}
          <input className={field} type="url" maxLength={400} value={mapLink}
            onChange={e => { setMapLink(e.target.value); setBadLink(false); }} />
        </label>
        <div className="sm:col-span-2">
          <button type="button" className={control} disabled={!mapLink.trim()} onClick={useMapLink}>{t("local.useLink")}</button>
          {badLink && <p role="alert" className="mt-2 text-xs">{t("local.badLink")}</p>}
          {Boolean(lat || lon) && !links && <p className="mt-2 text-xs">{t("local.invalidPoint")}</p>}
        </div>
      </div>}
      {label && <div className="mt-5 rounded-xl bg-[var(--bg-surface)] p-4">
        <h3 className="font-semibold">{t("local.plan", { area: label })}</h3>
        <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm">
          {checks.map(check => <li key={check}>{t(check)}</li>)}
        </ol>
      </div>}
      {links && <>
        <p className="mt-4 text-xs">{t("local.privacy")}</p>
        <div className="mt-2 flex flex-wrap gap-2">
          <button type="button" className={control} onClick={() => setMap(links.embed)}>{t("local.showMap")}</button>
          <a className={control} href={links.full} target="_blank" rel="noopener noreferrer">{t("local.openMap")}</a>
          {provider === "enabled" && category && <button type="button" className={control} disabled={busy} onClick={lookup}>
            {t(busy ? "local.loading" : "local.nearby")} · {t("local.category." + category)}
          </button>}
        </div>
        {provider === "unavailable" && <p className="mt-2 text-xs">{t("local.mapOnly")}</p>}
        {map === links.embed && <iframe title={t("local.title")} src={map} referrerPolicy="strict-origin-when-cross-origin"
          className="mt-3 h-[300px] w-full rounded-lg border border-[var(--border)]" />}
      </>}
      {nearby && <div className="mt-3 text-sm" aria-live="polite">
        {!nearby.data ? <p>{t("local.unavailable")}</p> :
          !nearby.data.places.length ? <p>{t("local.empty")}</p> : <>
            <p>{t("local.results")}{nearby.data.limited ? " " + t("local.limited") : ""}</p>
            <p className="mt-1">{t("local.useResults." + goal)}</p>
            <p className="mt-1 text-xs">{t("local.retrieved", { date: new Date(nearby.data.fetched_at).toLocaleDateString() })}</p>
            <ul className="mt-1 list-disc pl-5">
              {nearby.data.places.map(p => <li key={p.source_url}>
                <a className="underline" href={p.source_url} target="_blank" rel="noopener noreferrer">{p.name}</a>{" "}
                <span>· ~{p.distance_m} m</span>
              </li>)}
            </ul>
          </>}
      </div>}
      <p className="mt-4 text-xs">
        <a className="underline" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">
          © OpenStreetMap contributors
        </a>{" · "}{t("local.caution")}
      </p>
    </section>
  );
}
