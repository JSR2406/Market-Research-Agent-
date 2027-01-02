export type Assumptions={equipment:number;setup:number;stock:number;units:number;price:number;direct:number;packaging:number;shipping:number;fixed:number};
export type Idea={id:string;name:string;category:string;skill:string;location:string;unit:string;note:string;planning:string;example:Readonly<Assumptions>|null};
export type Result={startup:number;units:number;revenue:number;variable:number;gross:number;net:number;grossMargin:number|null;netMargin:number|null;breakEven:number|null;payback:number|null;contribution:number};
export const ideas:readonly Idea[];
export const planningFormats:readonly string[];
export const fields:readonly (keyof Assumptions)[];
export function estimate(values:Assumptions,volume?:number):Result|null;
export function discover(filters?:{query?:string;category?:string;skill?:string;location?:string;planning?:string;unpricedOnly?:boolean;budget?:number|null;affordableOnly?:boolean}):(Idea&{startup:number|null;affordable:boolean|null;fit:number;criteria:number})[];

export const regions:readonly string[]; export const stages:readonly string[];
export function growthPlan(region:string,stage:string,ideaId:string):{region:string|null;stateUrl:string;stage:string;sectorCheck:string;stageCheck:string;central:string[]}|null;
