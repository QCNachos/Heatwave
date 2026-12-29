export type Reading = {at:number; session:string|null; started:number|null; followers:number|null;
  viewers:number|null; secondary:number|null; check:"close"|"single"|"diverged"|"offline"};
export type Channel = {login:string; name:string; symbol:string|null; account:string;
  status:"fresh"|"stale"|"unavailable"; history:Reading[]};
export type Streams = {asOf:number; channels:Channel[]};
export type Call = {login:string; account:string; session:string; start:number; at:number;
  base:number; side:"higher"|"lower"; result?:"won"|"lost"|"tie"|"void"; end?:number; final?:number};
export const horizon = 15*60;
const safe = (n:unknown) => typeof n === "number" && Number.isSafeInteger(n) && n >= 0;
const id = (s:string) => typeof s === "string" && /^[1-9][0-9]{0,22}$/.test(s);
const login = (s:string) => typeof s === "string" && /^[a-z0-9_]{1,30}$/.test(s);

export function validFeed(d:Streams) {
  return safe(d?.asOf) && Array.isArray(d.channels) && d.channels.length > 0 &&
    d.channels.every(c => login(c.login) && id(c.account) && typeof c.name === "string" &&
      ["fresh","stale","unavailable"].includes(c.status) && Array.isArray(c.history) &&
      (c.status !== "fresh" || c.history.length > 0) && c.history.every((p,i) =>
        safe(p.at) && p.at <= d.asOf && (!i || c.history[i-1].at < p.at) &&
        (safe(p.followers) || p.followers === null) && (p.session === null ?
          p.viewers === null && p.check === "offline" :
          id(p.session) && safe(p.viewers) && ["single","diverged","close"].includes(p.check) &&
          (p.check !== "close" || safe(p.secondary)))));
}

export function readCalls(raw:string|null): Call[] {
  const a:Call[] = JSON.parse(raw ?? "[]");
  if (!Array.isArray(a) || a.length>100 || a.some(c=>!login(c.login) || !id(c.account) || !id(c.session)
    || !safe(c.at) || !safe(c.start) || !safe(c.base) || !["higher","lower"].includes(c.side)
    || (c.result !== undefined && !["won","lost","void","tie"].includes(c.result)))) throw Error("Invalid calls");
  return a;
}

export function eligible(c:Channel, now:number) {
  const p = c.history.at(-1);
  return !!p && c.status === "fresh" && p.check === "close" && p.viewers !== null &&
    p.session !== null && now >= p.at && now - p.at < 360;
}

export function makeCall(c:Channel, side:Call["side"], at:number):Call {
  if (!eligible(c,at)) throw Error("A current live reading is required.");
  const p=c.history.at(-1)!;
  return {login:c.login,account:c.account,session:p.session!,start:p.at,base:p.viewers!,side,at};
}

// Never grade across a restart, an offline interval, a sampling gap or a disagreement.
export function resolveCall(call:Call, feed:Streams):Call {
  if (call.result) return call;
  const channel = feed.channels.find(c=>c.account===call.account && c.login===call.login);
  const target = call.at + horizon;
  const invalid:Call = {...call,result:"void"};
  const points = channel?.history.filter(p=>p.at>=call.start);
  if (!points?.length || points[0].at!==call.start || points[0].viewers!==call.base) return invalid;
  let prev = call.start;
  for (const p of points) {
    if (p.at-prev>480 || p.session!==call.session || p.check!=="close" || p.viewers===null) return invalid;
    prev=p.at;
    if (p.at<target) continue;
    if (p.at>target+420) return invalid;
    const correct=(p.viewers>call.base)===(call.side==="higher");
    return {...call,end:p.at,final:p.viewers,result:p.viewers===call.base?"tie":correct?"won":"lost"};
  }
  return feed.asOf>target+420 ? invalid : call;
}

// Use the nearest sample to 15 minutes (±90s). Both counter series must
// agree on direction across the same uninterrupted broadcast.
export function audienceMove(c:Channel,now:number){
  if(!eligible(c,now))return null;
  const end=c.history.at(-1)!;
  let start:Reading|undefined;
  let prev=end.at;
  for(let i=c.history.length-1;i>=0;i--){
    const p=c.history[i];
    const span=end.at-p.at;
    if(span>horizon+90||prev-p.at>480||p.session!==end.session||p.check!=="close"||
       p.viewers==null||p.secondary==null)break;
    if(Math.abs(span-horizon)<=90&&(!start||Math.abs(span-horizon)<Math.abs(end.at-start.at-horizon)))start=p;
    prev=p.at;
  }
  if(!start||end.secondary==null)return null;
  const delta=end.viewers!-start.viewers!;
  if(Math.sign(delta)!==Math.sign(end.secondary-start.secondary!))return null;
  return {delta,seconds:end.at-start.at,base:start.viewers!,from:start.at};
}
