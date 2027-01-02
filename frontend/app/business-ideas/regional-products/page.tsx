"use client";
import {useMemo,useState} from "react";
import Link from "next/link";
import {SiteHeader} from "@/components/SiteHeader";
import odop from "@/lib/data/odop-v33.json";
import pulse from "@/lib/data/phonepe-merchants-q3-2026.json";
import {filterRegional,safeAdaptation,merchantCount,type OdopRow} from "@/lib/regional-products.mjs";
import {fields,estimate,type Assumptions} from "@/lib/business-ideas.mjs";
import "../ideas.css";
const meta=odop.meta,rows=odop.rows;
const states=Array.from(new Set(rows.map(r=>r.state))).sort(),sectors=Array.from(new Set(rows.map(r=>r.sector))).sort();
const fmt=(n:number)=>new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0}).format(n);
const labels={equipment:"Equipment (₹)",setup:"Setup/deposit (₹)",stock:"Opening stock/working cash (₹)",units:"Monthly units sold",price:"Price per unit (₹)",direct:"Product/other direct cost per unit (₹)",packaging:"Packaging per unit (₹)",shipping:"Seller-paid shipping per unit (₹)",fixed:"Monthly fixed operating costs (₹)"};
const empty=()=>Object.fromEntries(fields.map(k=>[k,""])) as Record<keyof Assumptions,string>;
export default function RegionalProducts(){
 const [state,setState]=useState("Maharashtra"),[district,setDistrict]=useState(""),[query,setQuery]=useState(""),[sector,setSector]=useState("");
 const [page,setPage]=useState({key:"",count:20});const [selected,setSelected]=useState<OdopRow|null>(null),[draft,setDraft]=useState(empty);
 const key=JSON.stringify([state,district,query,sector]),shown=page.key===key?page.count:20;
 const filtered=useMemo(()=>filterRegional(rows,{state,district,query,sector}),[state,district,query,sector]);
 const merchants=merchantCount(pulse,state);
 const complete=fields.every(k=>/^\d+$/.test(draft[k]));
 const r=complete?estimate(Object.fromEntries(fields.map(k=>[k,Number(draft[k])])) as Assumptions):null;
 return <><SiteHeader/><main className="page-shell ideas-shell">
 <header className="ideas-hero"><p className="ideas-kicker">Official regional product references · Dated snapshot</p><h1>Explore district product opportunities</h1><p>1,243 actual ODOP district-product records, separate from the 245 illustrative business ideas. These are regional references, not unique businesses, demand, profits, approval or investment recommendations.</p><Link href="/business-ideas">Back to business ideas and comparison</Link></header>
 <section className="ideas-panel"><h2>Source and scope</h2><p>{meta.title}, {meta.publisher}, 39 pages. All serials 1–1,243 extracted. Source header declares 773 districts; 774 distinct printed state/district label pairs were extracted, preserved without silent consolidation. 36 states/UT labels. A newer <a href="https://www.pib.gov.in/PressReleasePage.aspx?PRID=2288853&amp;lang=1&amp;reg=1" target="_blank" rel="noreferrer">2026 PIB release</a> reports 1,244 entries; this dated snapshot is intentionally not presented as latest or exhaustive.</p><a href={meta.source} target="_blank" rel="noreferrer">Official source PDF (V33, 31 Dec 2025)</a></section>
 <section className="ideas-panel"><h2>Filter public records</h2><div className="ideas-fields">
 <label>State / UT<select value={state} onChange={e=>{setState(e.target.value);setDistrict("")}}><option value="">All states</option>{states.map(s=><option key={s}>{s}</option>)}</select></label>
 <label>District search<input value={district} maxLength={120} onChange={e=>setDistrict(e.target.value)} placeholder="e.g. Pune"/></label>
 <label>Product search<input value={query} maxLength={120} onChange={e=>setQuery(e.target.value)} placeholder="e.g. saree"/></label>
 <label>Sector<select value={sector} onChange={e=>setSector(e.target.value)}><option value="">All sectors</option>{sectors.map(s=><option key={s}>{s}</option>)}</select></label></div>
 <p role="status">{filtered.length} of {rows.length} official records match; showing {Math.min(shown,filtered.length)}.</p>
 <div className="ideas-catalog">{filtered.slice(0,shown).map(item=><article className="ideas-card" key={item.row}><span className="ideas-kicker">{item.state} · {item.district}</span><h3>{item.product}</h3><p>{item.sector} · {item.category} (source labels)</p><p>Source record #{item.row} · PDF p. {item.page}</p><a href={meta.source+"#page="+item.page} target="_blank" rel="noreferrer">View source page</a><p className="ideas-note">Unpriced regional product reference. No demand, license or profit verification.</p>{safeAdaptation(item)?<button type="button" onClick={()=>{setSelected(item);setDraft(empty())}}>Explore lawful finished-goods resale quote</button>:<p className="ideas-note">Reference only. Check applicable sector rules; no operational startup recommendation.</p>}</article>)}</div>
 {filtered.length>shown&&<button type="button" onClick={()=>setPage({key,count:shown+20})}>Show 20 more records</button>}
 </section>
 <section className="ideas-panel"><h2>Optional quote-only adaptation</h2>{!selected?<p>Select an eligible finished-goods reference above to calculate your own hypothetical lawful resale or packaging scenario. Industrial, regulated and ambiguous records remain references only.</p>:<><h3>{selected.product} · {selected.district}</h3><p className="ideas-note">A research-only scenario for lawful finished goods; verify supplier authorization, IP/GI rights, permits, actual quotes and buyer interest first. No costs prefilled; all inputs local and temporary. Taxes, debt, owner labour and seasonality not included unless entered.</p><div className="ideas-fields compact">{fields.map(k=><label key={k}>{labels[k]}<input value={draft[k]} onChange={e=>setDraft(old=>({...old,[k]:e.target.value}))} inputMode="numeric" maxLength={12} placeholder="Unknown"/></label>)}</div><button type="button" onClick={()=>{setSelected(null);setDraft(empty())}}>Clear quote</button>{!r?<p role="status">Unknown or invalid values; no modeled profit until all inputs are valid, including explicit zero when appropriate.</p>:<dl className="ideas-metrics"><div><dt>Startup investment</dt><dd>{fmt(r.startup)}</dd></div><div><dt>Monthly revenue</dt><dd>{fmt(r.revenue)}</dd></div><div><dt>Gross profit / margin</dt><dd>{fmt(r.gross)} · {r.grossMargin===null?"Unknown":r.grossMargin.toFixed(1)+"%"}</dd></div><div><dt>Modeled operating profit / margin</dt><dd>{fmt(r.net)} · {r.netMargin===null?"Unknown":r.netMargin.toFixed(1)+"%"}</dd></div><div><dt>Break-even monthly units</dt><dd>{r.breakEven===null?"Not attainable":r.breakEven}</dd></div></dl>}</>}</section>
 <section className="ideas-panel"><h2>Digital-payment ecosystem context</h2><p>PhonePe Pulse public state aggregate, Q3 2026 (Jul–Sep), life-to-date unique merchants onboarded on PhonePe. {state||"No state selected"}.</p><p>{merchants===null?"State context unavailable; select one state.":merchants.toLocaleString("en-IN")+" registered merchants on PhonePe"}</p><p className="ideas-note">Not active merchants, sales, profit, all-market coverage, district demand or a ranking input. No transactions, merchant identities, credentials or live API calls. Restated series may change; pinned snapshot only.</p><a href="https://github.com/PhonePe/pulse/blob/1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c/data/map/merchant/hover/country/india/2026/3.json" target="_blank" rel="noreferrer">Source aggregate JSON</a>{" · "}<a href="https://www.phonepe.com/pulse/metric-definitions/" target="_blank" rel="noreferrer">Metric definitions</a>{" · "}<a href="/licenses/phonepe-pulse-cdla-2.0.txt" target="_blank" rel="noreferrer">CDLA-Permissive-2.0 license</a></section>
 </main></>;
}
