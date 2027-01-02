import { extraIdeas, planningFormats } from "./business-ideas-catalog.mjs";
export { planningFormats };
// Illustrative, hand-authored planning fixtures; no market survey or live prices.
const rows = [
["tiffin","Home tiffin service","Food","Cooking","Home",12000,4000,5000,320,100,55,4000,"meal","Check local food registration, hygiene, delivery and recurring orders."],
["bakery","Home bakery","Food","Cooking","Home",22000,5000,6000,100,350,180,6000,"order","Check food registration, packaging and shelf life."],
["snacks","Packaged snack preparation","Food","Cooking","Home",18000,6000,8000,500,80,45,5000,"pack","Verify food labeling, shelf life and retailer demand."],
["tea","Tea and snack kiosk","Food","Sales","Shop",35000,18000,7000,1000,30,14,12000,"serving","Check municipal permission, rent, footfall and food registration."],
["spice","Spice grinding and packing","Food","Making","Home",40000,8000,12000,400,110,65,6000,"pack","Verify food licensing, weights, ingredient sourcing and demand."],
["tailor","Tailoring and alterations","Services","Making","Home",16000,3000,3000,80,300,55,3500,"job","Validate local prices, machine maintenance and turnaround."],
["repair","Mobile repair counter","Services","Technical","Shop",24000,14000,14000,70,600,260,10000,"repair","Require repair training, safe parts and customer-device privacy."],
["cycle","Bicycle repair","Services","Technical","Shop",16000,10000,8000,100,220,60,6000,"job","Check tools, local cycling demand and workspace permissions."],
["laundry","Laundry collection and ironing","Services","Operations","Home",15000,3000,3000,340,45,15,4500,"item","Confirm electricity, transport, loss/damage liability and local demand."],
["cleaning","Home cleaning service","Services","Operations","Field",12000,3000,3000,35,1000,420,5500,"job","Check safe supplies, staffing, travel and customer liability."],
["beauty","Appointment-based beauty service","Services","Making","Home",22000,6000,7000,50,650,220,5000,"appointment","Training, hygiene, safe products and local rules required."],
["books","Bookkeeping assistance","Digital","Technical","Home",10000,3000,1000,12,2500,300,4000,"client-month","Verify competence and data privacy; not regulated tax advice."],
["design","Graphic design service","Digital","Technical","Home",15000,3000,1000,20,1200,150,4000,"job","Validate skill, software license and local client willingness to pay."],
["social","Local social media service","Digital","Sales","Home",8000,3000,1000,8,4500,750,5000,"client-month","Validate client contracts and avoid guaranteed reach claims."],
["web","Small business website setup","Digital","Technical","Home",18000,3000,2000,4,8500,1800,5000,"site","Confirm delivery scope, domain/hosting costs and support terms."],
["tuition","Small group tutoring","Education","Teaching","Home",6000,4000,1000,20,1000,100,3000,"student-month","Verify teaching ability, safeguarding and local demand."],
["skills","Basic computer classes","Education","Teaching","Shop",45000,12000,3000,20,1400,250,9000,"student-month","Check equipment, electricity, accessibility and instructor skill."],
["craft","Handmade gift products","Making","Making","Home",12000,3000,10000,100,300,150,5000,"item","Test designs, material costs, packaging and returns."],
["candles","Decorative candle making","Making","Making","Home",18000,4000,8000,120,200,95,5000,"item","Check fire safety, product labeling and seasonality."],
["bags","Reusable cloth bag making","Making","Making","Home",20000,4000,12000,250,110,65,5000,"bag","Confirm material costs, wholesale order sizes and quality."],
["print","Print and stationery service","Retail","Operations","Shop",65000,18000,20000,900,25,10,14000,"transaction","Check equipment service, rent, customer flow and stock."],
["grocery","Neighborhood grocery kiosk","Retail","Sales","Shop",35000,22000,65000,900,180,145,16000,"basket","Validate expiry losses, local competition, inventory and licenses."],
["social-shop","Instagram / WhatsApp product seller","Retail","Sales","Home",4000,3000,15000,100,450,285,3000,"order","Example direct cost includes product, packing, shipping subsidy, payment/platform fees and expected returns; replace with quotes."],
["resale","Curated online resale","Retail","Sales","Home",8000,4000,25000,100,450,300,5000,"order","Account for platform fees, returns, shipping and authenticity."],
["plant","Plant nursery and pots","Agriculture","Making","Field",18000,7000,12000,120,220,110,5500,"plant","Confirm water, weather, space and plant mortality."],
["compost","Compost production and bagging","Agriculture","Operations","Field",20000,8000,5000,150,150,60,7000,"bag","Check waste handling permission, contamination and buyer demand."],
["mushroom","Small mushroom cultivation","Agriculture","Making","Home",30000,7000,15000,140,180,90,8000,"kg","Training, temperature, contamination, perishability and sales critical."],
["parcel","Local parcel packing service","Logistics","Operations","Shop",18000,12000,8000,300,80,35,8500,"parcel","Check courier partnerships, packaging and liability."],
["delivery","Neighborhood delivery service","Logistics","Operations","Field",15000,5000,5000,400,60,30,7000,"delivery","Check transport costs, vehicle availability, insurance and safe workload."],
["photo","Product photography service","Digital","Technical","Home",35000,6000,2000,24,1800,250,6000,"shoot","Verify equipment skill, usage rights and client demand."],
["garden","Garden maintenance service","Services","Operations","Field",18000,3000,4000,35,900,300,5000,"visit","Check tools, travel, safety and seasonal demand."],
["furniture","Furniture refinishing","Making","Making","Shop",38000,18000,12000,25,2200,900,10000,"job","Check ventilation, training, workshop safety and material quotes."],
["water","Water purifier maintenance","Services","Technical","Field",18000,4000,10000,50,700,320,5500,"service","Training, hygiene, safe parts and warranty conditions required."]
];
export const ideas=Object.freeze([...rows.map(([id,name,category,skill,location,equipment,setup,stock,units,price,direct,fixed,unit,note])=>Object.freeze({id,name,category,skill,location,unit,note,planning:equipment+setup+stock<=15000?"Existing tools / service-led":equipment+setup+stock<=50000?"Small stock / basic tools":"Dedicated workspace / equipment",example:Object.freeze({equipment,setup,stock,units,price,direct:id==="social-shop"?direct-45:direct,packaging:id==="social-shop"?15:0,shipping:id==="social-shop"?30:0,fixed})})),...extraIdeas]);
export const fields=["equipment","setup","stock","units","price","direct","packaging","shipping","fixed"];
const max={equipment:100000000,setup:100000000,stock:100000000,units:1000000,price:1000000,direct:1000000,packaging:1000000,shipping:1000000,fixed:100000000};
export function estimate(values,volume=1){
 if(!values||!fields.every(k=>Number.isSafeInteger(values[k])&&values[k]>=0&&values[k]<=max[k])||![.6,1,1.3].includes(volume))return null;
 const {equipment,setup,stock,price,direct,packaging,shipping,fixed}=values, units=Math.floor(values.units*volume);
 const startup=equipment+setup+stock,revenue=units*price,variable=units*(direct+packaging+shipping),gross=revenue-variable,net=gross-fixed,contribution=price-direct-packaging-shipping;
 return {startup,units,revenue,variable,gross,net,grossMargin:revenue>0?gross/revenue*100:null,netMargin:revenue>0?net/revenue*100:null,breakEven:contribution>0?Math.ceil(fixed/contribution):null,payback:net>0?startup/net:null,contribution};
}
export function discover({query="",category="",skill="",location="",planning="",unpricedOnly=false,budget=null,affordableOnly=false}={}){
 if(typeof query!=="string"||query.length>100||typeof category!=="string"||typeof skill!=="string"||typeof location!=="string"||typeof planning!=="string"||typeof unpricedOnly!=="boolean"||typeof affordableOnly!=="boolean"||(budget!==null&&(!Number.isSafeInteger(budget)||budget<0||budget>300000000)))return [];
 const q=query.trim().toLowerCase();
 return ideas.filter(i=>(!q||[i.name,i.category,i.skill,i.location,i.planning].join(" ").toLowerCase().includes(q))&&(!category||i.category===category)&&(!planning||i.planning===planning)&&(!unpricedOnly||i.example===null)).map(i=>{
 const startup=estimate(i.example)?.startup??null,affordable=budget===null||startup===null?null:startup<=budget;
 const matches=[skill?i.skill===skill:null,location?i.location===location:null].filter(x=>x!==null);
 return {...i,startup,affordable,fit:matches.filter(Boolean).length,criteria:matches.length};
 }).filter(i=>!affordableOnly||i.affordable===true).sort((a,b)=>(Number(b.affordable===true)-Number(a.affordable===true))||b.fit-a.fit||(a.startup??Infinity)-(b.startup??Infinity)||a.id.localeCompare(b.id));
}

export const regions=Object.freeze(["Andaman and Nicobar Islands","Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chandigarh","Chhattisgarh","Dadra and Nagar Haveli and Daman and Diu","Delhi","Goa","Gujarat","Haryana","Himachal Pradesh","Jammu and Kashmir","Jharkhand","Karnataka","Kerala","Ladakh","Lakshadweep","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Puducherry","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal"]);
export const stages=Object.freeze(["Exploring","Starting","Operating / growing"]);
const stateLinks={Maharashtra:"https://www.nsws.gov.in/portal/maharashtra","Madhya Pradesh":"https://www.nsws.gov.in/portal/madhyapradesh",Gujarat:"https://www.nsws.gov.in/portal/gujarat"};
const categoryGuidance={"Waste & circular economy":"Confirm local municipal permissions, separate dry recyclables from wet streams, and check authorized recyclers; finished compost redistribution is a separate finished-product activity, not kitchen-waste collection. No hazardous material processing.",Food:"Ask about food registration, hygiene and any currently open food-processing assistance.",Making:"Check manufacturing approvals, workshop safety, equipment support and quality standards.",Retail:"Check local trade registration, stock/working-capital finance, returns and tax obligations.",Logistics:"Check vehicle/courier permissions, insurance, packaging and logistics support.",Agriculture:"Check agricultural or food-processing department support, land/water suitability and local office guidance.",Digital:"Check enterprise registration, digital skills/market-access support and client data protection.",Education:"Check local operating and safeguarding requirements and skills support.",Services:"Check trade/professional permission, skills training and local enterprise support."};
export function growthPlan(region,stage,ideaId){
 if(typeof region!=="string"||(!regions.includes(region)&&region!=="")||!stages.includes(stage)||(ideaId!=="custom"&&!ideas.some(i=>i.id===ideaId)))return null;
 const idea=ideas.find(i=>i.id===ideaId);
 return {region:region||null,stateUrl:stateLinks[region]||"https://www.nsws.gov.in/state-list",stage,
  sectorCheck:idea?(categoryGuidance[idea.category]??idea.note):"Identify your business activity and confirm applicable licenses before comparing schemes.",
  stageCheck:stage==="Exploring"?"Validate demand and current local quotations before committing capital.":stage==="Starting"?"Prepare an itemized project estimate and confirm registrations, approvals and lender requirements.":"Review existing sales, working-capital cycle, registrations and expansion needs before seeking support.",
  central:["Udyam registration (official free portal)","Ministry MSME central/state scheme discovery","MyScheme entrepreneurship search","NSWS Know Your Approvals (indicative)","MSME Development and Facilitation Office / local District Industries Centre"]
 };
}
