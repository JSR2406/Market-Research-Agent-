"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";
import { ideas, discover, estimate, fields, regions, stages, growthPlan, type Assumptions } from "@/lib/business-ideas.mjs";
import "./ideas.css";
const labels={equipment:"Equipment (₹)",setup:"Setup/deposit (₹)",stock:"Opening stock/working cash (₹)",units:"Monthly units sold",price:"Price per unit (₹)",direct:"Product/other direct costs per unit (₹)",packaging:"Packaging per unit (₹)",shipping:"Shipping paid per unit (₹)",fixed:"Monthly fixed operating costs (₹)"};
const money=(v:number)=>new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0}).format(v);
const percent=(v:number|null)=>v===null?"Unknown":v.toFixed(1)+"%";
const opts=(key:"category"|"skill"|"location")=>Array.from(new Set(ideas.map(i=>i[key]))).sort();
const empty=Object.fromEntries(fields.map(k=>[k,""])) as Record<keyof Assumptions,string>;
type Draft=Record<keyof Assumptions,string>;
const draftFor=(v:Readonly<Assumptions>):Draft=>Object.fromEntries(fields.map(k=>[k,String(v[k])])) as Draft;
function parse(d:Draft):Assumptions|null{
 if(fields.some(k=>!/^\d+$/.test(d[k])))return null;
 return Object.fromEntries(fields.map(k=>[k,Number(d[k])])) as Assumptions;
}
function Select({label,value,onChange,options}:{label:string;value:string;onChange:(v:string)=>void;options:string[]}){
 return <label>{label}<select value={value} onChange={e=>onChange(e.target.value)}><option value="">Any</option>{options.map(x=><option key={x}>{x}</option>)}</select></label>
}
export default function IdeasPage(){
 const [query,setQuery]=useState(""),[category,setCategory]=useState(""),[skill,setSkill]=useState(""),[location,setLocation]=useState(""),[budget,setBudget]=useState("50000"),[only,setOnly]=useState(false);
 const [selected,setSelected]=useState<string[]>(["tiffin","social-shop"]);
 const [drafts,setDrafts]=useState<Record<string,Draft>>({});
 const [customName,setCustomName]=useState("Custom idea");
 const [volume,setVolume]=useState(.6);
 const [region,setRegion]=useState(""),[stage,setStage]=useState(stages[0]),[growthIdea,setGrowthIdea]=useState("social-shop");
 const plan=growthPlan(region,stage,growthIdea);
 const validBudget=budget===""||(/^\d+$/.test(budget)&&Number(budget)<=300000000);
 const cap=budget===""?null:validBudget?Number(budget):null;
 const results=useMemo(()=>validBudget?discover({query,category,skill,location,budget:cap,affordableOnly:only&&cap!==null}):[],[query,category,skill,location,cap,validBudget,only]);
 const toggle=(id:string)=>setSelected(old=>old.includes(id)?old.filter(x=>x!==id):old.length<3?[...old,id]:old);
 const data=(id:string)=>drafts[id]??(id==="custom"?empty:draftFor(ideas.find(i=>i.id===id)!.example));
 const change=(id:string,key:keyof Assumptions,v:string)=>setDrafts(old=>({...old,[id]:{...data(id),[key]:v}}));
 return <><SiteHeader/><main className="page-shell ideas-shell"><header className="ideas-hero"><p className="ideas-kicker">Business discovery · Local planning prototype</p><h1>Find a business you can start</h1><p>Explore {ideas.length} illustrative small-business ideas in India. Compare up to three options and edit the numbers to suit your own quotes. No market demand or profits are verified.</p></header>
 <section className="ideas-panel" aria-labelledby="filter-title"><h2 id="filter-title">1. Find your fit</h2><div className="ideas-fields">
 <label>Search ideas<input value={query} maxLength={100} onChange={e=>setQuery(e.target.value)} placeholder="Food, online seller, tailoring…"/></label>
 <label>Available startup budget (₹)<input inputMode="numeric" value={budget} onChange={e=>setBudget(e.target.value)} maxLength={12} placeholder="Unknown"/></label>
 <Select label="Business category" value={category} onChange={setCategory} options={opts("category")}/>
 <Select label="Your skill" value={skill} onChange={setSkill} options={opts("skill")}/>
 <Select label="Preferred workspace" value={location} onChange={setLocation} options={opts("location")}/>
 <label className="ideas-check"><input type="checkbox" checked={only} disabled={cap===null} onChange={e=>setOnly(e.target.checked)}/> Only within example budget</label>
 </div>{!validBudget&&<p role="alert">Enter whole INR between 0 and 300,000,000, or leave blank for unknown.</p>}<p className="ideas-note">Ranked by example budget fit, selected skill/workspace matches, then lower example startup investment. No profitability or demand ranking. Workspace means operating format, not local city-level demand.</p></section>
 <section aria-labelledby="compare-title" className="ideas-panel"><div className="ideas-heading"><h2 id="compare-title">2. Compare your shortlist ({selected.length}/3)</h2><button type="button" onClick={()=>toggle("custom")} disabled={!selected.includes("custom")&&selected.length===3}>{selected.includes("custom")?"Remove custom idea":"Add your own idea"}</button></div>
 <label className="ideas-scenario">Sales scenario<select value={volume} onChange={e=>setVolume(Number(e.target.value))}><option value={.6}>Lower sales (60% of base units)</option><option value={1}>Base sales (100%)</option><option value={1.3}>Higher sales (130%)</option></select></label>
 <p className="ideas-note">All base values are hypothetical, not current market quotations. Direct product costs include stock consumed, fees and returns allowance where relevant; packaging and shipping paid by you are separate inputs. Do not enter them twice. Fixed costs include rent, utilities, wages and agreed monthly overhead. Opening stock is initial working capital, not a second monthly expense. Taxes, debt, owner labour unless entered, and seasonality are not included.</p>
 <div className="ideas-compare">{selected.map(id=>{
 const idea=ideas.find(i=>i.id===id),d=data(id),parsed=parse(d),r=parsed?estimate(parsed,volume):null,base=parsed?estimate(parsed):null;
 return <article key={id} className="ideas-card"><div className="ideas-heading"><h3>{idea?.name??customName}</h3><button type="button" aria-label={"Remove "+(idea?.name??"custom idea")} onClick={()=>toggle(id)}>Remove</button></div>
 {id==="custom"&&<label>Idea name (optional; no personal details)<input value={customName} maxLength={80} onChange={e=>setCustomName(e.target.value)}/></label>}
 <p className="ideas-note">{idea?.note??"Enter your own assumptions; unknown inputs remain uncalculated."}</p>
 <div className="ideas-fields compact">{fields.map(k=><label key={k}>{labels[k]}{["units","price","direct","packaging","shipping"].includes(k)&&idea?" · "+idea.unit:""}<input inputMode="numeric" maxLength={12} value={d[k]} onChange={e=>change(id,k,e.target.value)} placeholder="Unknown"/></label>)}</div>
 <button type="button" onClick={()=>setDrafts(old=>({...old,[id]:idea?draftFor(idea.example):empty}))}>{idea?"Reset example":"Clear inputs"}</button>
 {!r||!base?<p role="status">Unknown or invalid values. Enter all fields as nonnegative whole numbers within planning limits.</p>:<dl className="ideas-metrics">
 <div><dt>Startup investment</dt><dd>{money(r.startup)}</dd></div><div><dt>Capital check</dt><dd>{cap===null?"Budget unknown":r.startup<=cap?"Within budget":"Gap "+money(r.startup-cap)}</dd></div>
 <div><dt>Scenario units / month</dt><dd>{r.units.toLocaleString("en-IN")}</dd></div><div><dt>Revenue / month</dt><dd>{money(r.revenue)}</dd></div><div><dt>Direct costs / month</dt><dd>{money(r.variable)}</dd></div><div><dt>Gross profit / margin</dt><dd>{money(r.gross)} · {percent(r.grossMargin)}</dd></div><div><dt>Modeled operating profit / margin</dt><dd className={r.net<0?"ideas-loss":""}>{money(r.net)} · {percent(r.netMargin)}</dd></div><div><dt>Operating break-even units/month</dt><dd>{r.breakEven===null?"Not attainable at this unit contribution":r.breakEven.toLocaleString("en-IN")}</dd></div><div><dt>Simple startup payback</dt><dd>{r.payback===null?"No positive surplus":r.payback.toFixed(1)+" months"}</dd></div><div><dt>Base scenario operating profit</dt><dd>{money(base.net)}</dd></div></dl>}
 </article>})}</div>{selected.length===0&&<p>Select ideas below, or add a custom idea.</p>}</section>
 <section className="ideas-panel" aria-labelledby="catalog-title"><h2 id="catalog-title">3. Explore catalog</h2><p role="status">{results.length} of {ideas.length} ideas match your filters. No exhaustive coverage implied.</p><div className="ideas-catalog">{results.map(i=><article key={i.id} className="ideas-card"><span className="ideas-kicker">{i.category} · {i.location}</span><h3>{i.name}</h3><p>Example startup: <strong>{money(i.startup)}</strong></p><p>{i.affordable===null?"Budget unknown":i.affordable?"Fits example budget":"Above example budget"} · {i.criteria?i.fit+"/"+i.criteria+" preferences match":"No preferences selected"}</p><p className="ideas-note">{i.note}</p><button type="button" disabled={!selected.includes(i.id)&&selected.length===3} aria-pressed={selected.includes(i.id)} onClick={()=>toggle(i.id)}>{selected.includes(i.id)?"Remove from comparison":"Compare idea"}</button></article>)}</div></section>
 <section className="ideas-panel" aria-labelledby="growth-title"><h2 id="growth-title">4. Grow with government support</h2><p>Explore support and policies for your chosen business and state. This is a discovery checklist, not an eligibility decision, subsidy promise, or approval. No personal identifiers or application are collected.</p><div className="ideas-fields"><Select label="State or union territory" value={region} onChange={setRegion} options={[...regions]}/><label>Business stage<select value={stage} onChange={e=>setStage(e.target.value)}>{stages.map(s=><option key={s}>{s}</option>)}</select></label><label>Business for growth plan<select value={growthIdea} onChange={e=>setGrowthIdea(e.target.value)}>{ideas.map(i=><option key={i.id} value={i.id}>{i.name}</option>)}<option value="custom">Custom business</option></select></label></div>
 {plan&&<div className="ideas-growth"><h3>{plan.region?"Explore support for "+plan.region:"Region not selected"}</h3><p>{plan.stageCheck}</p><p>{plan.sectorCheck}</p><ul><li><a href={plan.stateUrl} target="_blank" rel="noreferrer">{plan.region?"Find state policies and approval resources for "+plan.region:"Choose a state in the NSWS official directory"}</a>. Confirm current policy, district rules, dates and whether your business qualifies.</li><li><a href="https://ubp.msme.gov.in/" target="_blank" rel="noreferrer">Ministry MSME Udyami Bharat</a> and <a href="https://www.myscheme.gov.in/search" target="_blank" rel="noreferrer">MyScheme</a>: discover central/state support; check business type and stage requirements.</li><li><a href="https://udyamregistration.gov.in/" target="_blank" rel="noreferrer">Official free Udyam portal</a>: verify applicability before registering.</li><li><a href="https://www.nsws.gov.in/portal/investor-decision" target="_blank" rel="noreferrer">Know Your Approvals</a> is indicative, not permission. Ask your local District Industries Centre or <a href="https://www.dcmsme.gov.in/MSME_DIS.aspx" target="_blank" rel="noreferrer">MSME regional field office</a> for current guidance.</li></ul><p className="ideas-note">For financing, ask the lender about applicable MUDRA, PMEGP and credit-guarantee schemes; no automatic eligibility, sanction, benefit amount or current rate is asserted. Existing Saathi scheme information needs source verification before decisions. Region selection does not alter example margin or demand assumptions.</p><div className="ideas-heading"><Link href="/schemes">Explore Saathi schemes (separate backend workflow)</Link><Link href="/advisor">Open Saathi growth advisor</Link></div></div>}</section>
 <aside className="ideas-panel"><h2>Before you invest</h2><p>Validate demand with customer interviews and sample orders; collect current local setup, supplier, shipping and platform quotes; verify licenses and tax obligations. The Ministry of MSME <a href="https://my.msme.gov.in/MyMsmeMob/MsmeProjectProfile/Home.htm" target="_blank" rel="noreferrer">project profile index</a> is a discovery reference, not a source of the displayed costs or margins. Historic estimates may be outdated. This tool is not financial advice.</p><Link href="/research">Continue to Saathi research</Link></aside></main></>
}
