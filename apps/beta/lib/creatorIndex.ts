import {audienceMove, type Channel} from "./calls.ts";

export type Pair={start:number;end:number};
export const formatLevel=(n:number)=>n.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
export function level(pairs:Pair[]){
  if(!pairs.length||pairs.some(({start,end})=>!Number.isSafeInteger(start)||start<=0||!Number.isSafeInteger(end)||end<0))return null;
  return pairs.reduce((sum,p)=>sum+100*p.end/p.start,0)/pairs.length;
}
export function parseCount(value:string){
  const s=value.trim();
  return /^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(s)?Number(s.replaceAll(",","")):NaN;
}
export function quote(c:Channel,now:number){
  const p=c.history.at(-1);
  const change=audienceMove(c,now);
  const score=change?level([{start:change.base,end:change.base+change.delta}]):null;
  const reason=c.status!=="fresh"||!p||now-p.at>=360?"Check expired":
    !p.session?"Offline":p.check!=="close"?"Unconfirmed":
    change?.base===0?"Zero start":!change?"Waiting for a valid window":null;
  return {channel:c,p,change,score,reason};
}
