import {variants} from "./compare.ts";
import {funding} from "./momentum.ts";

export type Point={activity:number;floor:number;bonus:number;index:number;v3:number};
export function series(hours:number[]):Point[]{
  if(hours.length<4 || !Array.from(hours).every(n=>Number.isFinite(n) && n>=0 && n<=Number.MAX_SAFE_INTEGER))
    throw new RangeError("Need a complete run");
  let floor=0;
  const out=[];
  for(let h=0;h<hours.length;h++){
    const activity=hours[h]/1000;
    floor=Math.max(activity/4,floor*.9);
    if(h<3)continue;
    const bonus=Math.max(0,activity-hours[h-2]/1000)/4;
    out.push({activity,floor,bonus,index:Math.max(floor,activity+bonus),v3:variants(hours.slice(h-3,h+1)).net});
  }
  return out;
}

export type Side=1|-1;
export type Ticket={side:Side;stake:number;entry:number;hour:number;carry:number};
export const LIFE=24*21;
export const FEE=.00025;
const valid=(n:number)=>Number.isFinite(n)&&n>0;
function impact(stake:number){
  // Every $100 of signed paper demand moves the quote by 0.5 percentage points.
  if(!Number.isInteger(stake)||stake<1||stake>1000)throw new RangeError("Order size");
  return stake/20000;
}
export function book(index:number,flow:number,order?:{stake:number;side:Side}|null){
  if(!valid(index)||!Number.isFinite(flow)||Math.abs(flow)>100)throw new RangeError("Paused market");
  const premium=flow/1250;
  const shift=order?order.side*impact(order.stake):0;
  const mark=index*(1+premium+shift);
  const fill=index*(1+premium+shift/2);
  return {index,mark,fill,rate:funding({index,mark})};
}
export function open(index:number,flow:number,hour:number,side:Side,stake:number,cash:number,vault:number):Ticket{
  if(!valid(cash)||!valid(vault)||stake>cash||stake>vault||!Number.isSafeInteger(hour)||hour<0
    ||(side!==1&&side!==-1))throw new RangeError("Insufficient backing or invalid ticket");
  const entry=book(index,flow,{stake,side}).fill;
  return {side,stake,entry,hour,carry:0};
}
export function accrue(t:Ticket,index:number,flow:number):Ticket{
  const {rate,mark}=book(index,flow,t);
  return {...t,carry:t.carry-t.side*t.stake*(mark/t.entry)*rate};
}
export function close(t:Ticket,index:number,flow:number){
  const exit=book(index,flow,t).fill;
  const ratio=exit/t.entry;
  const move=t.side*t.stake*(ratio-1);
  const fees=t.stake*FEE*(1+ratio);
  const raw=move+t.carry-fees;
  if(!Number.isFinite(raw))throw new RangeError("Invalid payout");
  // Inclusive payoff limits. Fees stay in the counterparty pool.
  const net=Math.min(t.stake,Math.max(-t.stake,raw));
  return {exit,move,fees,net,raw,limit:Math.abs(raw)>=t.stake};
}

export type Receipt=Ticket&ReturnType<typeof close>&{end:number;reason:string};
export type State={hour:number;cash:number;vault:number;ticket:Ticket|null;history:Receipt[]};
export function initial():State{
  return {hour:0,cash:1000,vault:10000,ticket:null,history:[]};
}
export type Frame={index:number;flow:number;floorOnly?:boolean};
export function enter(s:State,frames:Frame[],side:Side,stake:number):State{
  if(s.ticket||s.hour>=frames.length-1||frames[s.hour].floorOnly)throw new RangeError("Unavailable");
  const q=frames[s.hour];
  const ticket=open(q.index,q.flow,s.hour,side,stake,s.cash,s.vault);
  return {...s,ticket,cash:s.cash-stake,vault:s.vault-stake};
}
export function exit(s:State,frames:Frame[],reason="Closed"):State{
  const t=s.ticket;
  if(!t)throw new RangeError("No ticket");
  const q=frames[s.hour];
  const result=close(t,q.index,q.flow);
  const receipt={...t,...result,end:s.hour,reason};
  return {...s,cash:s.cash+(t.stake+result.net),vault:s.vault+(t.stake-result.net),
    ticket:null,history:[receipt,...s.history]};
}
export function advance(s:State,frames:Frame[],count=1){
  if(!Number.isSafeInteger(count)||count<1)throw new RangeError("Invalid interval");
  let next:State=s;
  for(let i=0;i<count&&next.hour<frames.length-1;i++){
    const q=frames[next.hour];
    const ticket=next.ticket?accrue(next.ticket,q.index,q.flow):null;
    next={...next,ticket,hour:next.hour+1};
    if(!ticket)continue;
    const now=frames[next.hour];
    const result=close(ticket,now.index,now.flow);
    const reason=result.limit?(result.net>0?"Gain cap":"Loss cap"):
      next.hour-ticket.hour>=LIFE?"21 days":next.hour===frames.length-1?"Replay end":"";
    if(reason)return exit(next,frames,reason);
  }
  return next;
}
