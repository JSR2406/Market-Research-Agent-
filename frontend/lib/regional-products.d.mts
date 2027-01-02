export type OdopRow={row:number;page:number;state:string;district:string;product:string;category:string;sector:string};
export function filterRegional(rows:OdopRow[],filters?:{state?:string;district?:string;query?:string;sector?:string}):OdopRow[];
export function safeAdaptation(row:OdopRow|null):boolean;
export function merchantCount(raw:unknown,state:string):number|null;
