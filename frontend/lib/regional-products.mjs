// Pure filtering of dated public records, not business recommendations.
export function filterRegional(rows,{state="",district="",query="",sector=""}={}){
 if(![state,district,query,sector].every(x=>typeof x==="string"&&x.length<=120))return [];
 const q=query.trim().toLowerCase(),d=district.trim().toLowerCase();
 return rows.filter(r=>(!state||r.state===state)&&(!d||r.district.toLowerCase().includes(d))&&(!sector||r.sector===sector)&&(!q||[r.product,r.district,r.state,r.sector].join(" ").toLowerCase().includes(q)));
}
export function safeAdaptation(row){
 // Conservative: only clearly named ordinary finished craft/textiles, never production instructions.
 return !!row&&["Handloom","Textile","Handicraft"].includes(row.sector)&&/saree|sari|shawl|scarf|stole|embroidery|cloth bag|cotton bag|jute bag|mat products|handloom|textile|garment/i.test(row.product)&&!(/wood|leather|ivory|wildlife|bone|horn|fur|silk cocoon|chemical|dye|firework|weapon|tobacco|alcohol|medicine|drug/i.test(row.product));
}
export function merchantCount(raw,state){
 if(typeof state!=="string"||state.length>120)return null;
 const key=state.toLowerCase().replaceAll(" and "," & ").trim();
 const entry=raw?.data?.hoverData?.[key];
 return Number.isSafeInteger(entry?.registeredCount)&&entry.registeredCount>=0?entry.registeredCount:null;
}
