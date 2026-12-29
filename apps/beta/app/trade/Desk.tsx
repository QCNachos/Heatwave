"use client";
import {useEffect,useState} from "react";
import {Play,Pause,RotateCcw,ArrowUpRight,ArrowDownRight} from "lucide-react";
import {advance,book,close,enter,exit,initial,series,LIFE,type Side,type State} from "@/lib/v4";
import results from "./results.json";
import archive from "../momentum/replay.json";

// Two independent, illustrative input paths. Units below are thousands.
const views=[8,9,9,10,12,14,11,10,14,18,21,19,23,29,36,45,55,61,65,65,65,65,58,48,32,19,12,7,4,7,13,25,39,52,51,42,38,33,31,34,43,52,66,84,93,97,100,100,100,94];
const audience=[3,4,5,5,4,6,6,7,9,10,9,10,11,13,16,22,30,37,42,42,42,42,46,40,28,20,10,5,3,3,4,6,9,13,18,21,27,29,24,23,25,32,37,39,45,50,56,56,56,58];
const paths=[
  {name:"Clavicular",detail:"Illustration · YouTube 60% / Twitch 40%",start:10,
    hours:views.map((v,i)=>v*600+audience[i]*400)},
  {name:"30 days",detail:"Clavicular · synthetic YouTube views · April 2025",start:8,hours:results.month},
  ...archive.filter(x=>x.sample).map(x=>({name:x.source,detail:x.source==="Twitch"?"Archived sampled chat arrivals":"Archived net video views",start:2,hours:x.sample!})),
];
// Scripted other traders, independent of the audience counter. Every run is repeatable.
const tapes=paths.map(p=>series(p.hours).map((x,i)=>({...x,floorOnly:x.index===x.floor,
  flow:Math.round(56*Math.sin(i*.64)+34*Math.cos(i*.22))})));
const n=(v:number,d=2)=>v.toLocaleString("en-US",{maximumFractionDigits:d,minimumFractionDigits:d});
const price=(v:number)=>n(v,v===0?0:v<1?5:2);
const usd=(v:number)=>(v<0?"−$":"$")+n(Math.abs(v));
function Chart({tape,s}:{tape:typeof tapes[number];s:State}){
  const first=Math.max(0,s.hour-36);
  const points=tape.slice(first,s.hour+1).map((p,i)=>{
    const h=first+i;
    const order=s.ticket&&s.ticket.hour<=h?s.ticket:s.history.find(t=>t.hour<=h&&t.end>h);
    return {...p,mark:book(p.index,p.flow,order).mark};
  });
  const max=Math.max(...points.flatMap(x=>[x.index,x.mark,x.v3]))*1.07;
  const x=(i:number)=>10+550*i/(points.length-1);
  const y=(v:number)=>218-202*v/max;
  const line=(key:"mark"|"index"|"v3")=>points.map((p,i)=>x(i)+","+y(p[key])).join(" ");
  const last=points.length-1;
  return <svg viewBox="0 0 650 255" role="img" aria-label="Paper price in orange, V4 index in white, V3 trial in purple">
    <defs><linearGradient id="tradeFill" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#ff854a" stopOpacity=".26"/><stop offset="1" stopColor="#ff854a" stopOpacity="0"/></linearGradient></defs>
    {[0,.25,.5,.75,1].map(k=><g key={k}><path stroke="#ffffff16" d={"M10 "+y(k*max)+"h550"}/><text x="643" textAnchor="end" y={y(k*max)+5}>{price(k*max)}</text></g>)}
    <polygon points={"10,218 "+line("mark")+" 560,218"} fill="url(#tradeFill)"/>
    <polyline points={line("v3")} className="v4-old" strokeDasharray="5 5"/>
    <polyline points={line("index")} stroke="#efedee" strokeWidth="2"/>
    <polyline points={line("mark")} stroke="#ff854a" strokeWidth="3"/>
    {s.ticket&&s.ticket.entry<=max&&<path stroke="#6ce0b6" strokeDasharray="4 4" d={"M10 "+y(s.ticket.entry)+"h550"}/>}
    <circle r="5" cx="560" cy={y(points[last].mark)} fill="#ff9955"/>
    {points.map((_,i)=>i%Math.ceil(last/5)===0&&<text key={i} x={x(i)} y="245" textAnchor={i?"middle":"start"}>H{first+i+4}</text>)}
  </svg>;
}
function Desk({id}:{id:number}){
  const tape=tapes[id],path=paths[id];
  const start=()=>({...initial(),hour:path.start});
  const [s,set]=useState(start);
  const [playing,play]=useState(false);
  const [stake,size]=useState(100);
  const {hour,ticket:t}=s;
  const done=hour===tape.length-1;
  const p=tape[hour],q=book(p.index,p.flow,t);
  const pnl=t&&close(t,p.index,p.flow);
  const canOpen=!done&&!t&&!p.floorOnly&&s.cash>=stake&&s.vault>=stake;
  function step(count:number){
    const next=advance(s,tape,count);
    if(next.hour===tape.length-1||(t&&!next.ticket))play(false);
    set(next);
  }
  useEffect(()=>{
    if(!playing)return;
    const timer=setTimeout(()=>step(1),1100);
    return ()=>clearTimeout(timer);
  },[playing,s]);
  function trade(side:Side){
    play(false);
    set(enter(s,tape,side,stake));
  }
  return <>
    <div className="v4-layout">
      <div className="v4-panel">
        <div className="v4-between"><small>{path.detail}</small><b>H{hour+4} / {path.hours.length}</b></div>
        <div className="mo-stats">
          <div>Paper price<strong className="accent">{price(q.mark)}</strong></div>
          <div>V4 index<strong>{price(p.index)}</strong></div>
          <div>Hourly funding<strong>{n(100*q.rate,3)}%</strong></div>
        </div>
        <Chart tape={tape} s={s}/>
        <div className="v4-key"><span>● Market</span><span>● V4 index</span><span>┄ V3 trial</span>{t&&<span>┄ Entry</span>}</div>
        <div className="v4-controls">
          <button disabled={done} onClick={()=>play(!playing)}>{playing?<Pause size={15}/>:<Play size={15}/>}{playing?"Pause":"Play"}</button>
          {[1,6,24].map(k=><button key={k} disabled={done} onClick={()=>{play(false);step(k)}}>+{k}h</button>)}
          <button disabled={!!t} onClick={()=>{play(false);set(start())}}><RotateCcw size={14}/> Reset</button>
        </div>
        <details><summary>Check this hour’s math</summary>
          {id===0&&<>
            <p>YouTube · {n(views[hour+3]*1000,0)} views × 60% = {n(views[hour+3]*600,0)}<br/>
            Twitch · {n(audience[hour+3]*1000,0)} viewer-hours × 40% = {n(audience[hour+3]*400,0)}</p>
            <p>Actual share of this hour’s activity · YouTube {n(60*views[hour+3]/p.activity,1)}% / Twitch {n(40*audience[hour+3]/p.activity,1)}%</p>
          </>}
          <p>Latest hourly counts · {path.hours.slice(hour,hour+4).map(v=>n(v,0)).join(" → ")}</p>
          <p>Increase over two hours ago · {n(path.hours[hour+3]-path.hours[hour+1],0)}. Previous floor · {price(tape[hour-1].floor)}.</p>
          <p>{price(p.activity)} activity + {price(p.bonus)} bonus, with a floor of {price(p.floor)}. The higher value sets the index.</p>
          <p>Other traders contribute {n(p.flow*.08)}% to the premium. Your open order contributes {n(t?t.side*t.stake/200:0)}%. {q.rate>0?"Longs pay":q.rate<0?"Shorts pay":"Neither side pays"} this hour.</p>
        </details>
      </div>
      <div className="v4-panel v4-ticket">
        <div className="v4-between"><b>{t?(t.side===1?"Long position":"Short position"):"Paper order"}</b><small>USD</small></div>
        <div className="v4-between">Available cash <b>{usd(s.cash)}</b></div>
        {t&&pnl?<div aria-live="polite">
          <div className="v4-between">Locked per side <b>{usd(t.stake)}</b></div>
          <div className="v4-between">Entry → exit <b>{price(t.entry)} → {price(pnl.exit)}</b></div>
          <div className="v4-between">Price move <b>{usd(pnl.move)}</b></div>
          <div className="v4-between">Funding <b>{usd(t.carry)}</b></div>
          <div className="v4-between">Fees <b>{usd(-pnl.fees)}</b></div>
          <div className="v4-between">Net if closed <b className={pnl.net>=0?"v4-up":"v4-down"}>{usd(pnl.net)}</b></div>
          <button className="action" onClick={()=>{play(false);set(exit(s,tape))}}>Close position</button>
          <small>Held {hour-t.hour}h · Up to {Math.min(t.hour+LIFE,tape.length-1)-hour}h left</small>
        </div>:<>
          <label>Stake <b>{usd(stake)}</b><input type="range" min={10} max={1000} step={10} value={stake} onChange={e=>size(+e.target.value)}/></label>
          <div className="mo-tabs">{[10,100,250,500].map(v=><button key={v} aria-pressed={v===stake} onClick={()=>size(v)}>${v}</button>)}</div>
          {([1,-1] as const).map(side=><button key={side} disabled={!canOpen} className={"v4-open "+(side===1?"v4-up":"v4-down")} onClick={()=>trade(side)}>
            {side===1?<ArrowUpRight size={18}/>:<ArrowDownRight size={18}/>}{side===1?"Long":"Short"} <b>{price(book(p.index,p.flow,{stake,side}).fill)}</b></button>)}
          <small>{done?"End of replay. Reset to start again.":p.floorOnly?"Floor active. New orders paused.":!canOpen?"Insufficient cash or vault backing.":"Maximum gain or loss including fees and funding is "+usd(stake)+"."}</small>
        </>}
        <div className="v4-between">Free vault cash <b>{usd(s.vault)}</b></div>
      </div>
    </div>
    {s.history.length>0&&<div className="mo-scroll"><table><thead><tr>{["Position","Hours","Entry","Exit","Carry","Net","Reason"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{s.history.map((r,i)=><tr key={i}><td>{r.side===1?"Long":"Short"} {usd(r.stake)}</td><td>{r.end-r.hour}</td><td>{price(r.entry)}</td><td>{price(r.exit)}</td><td>{usd(r.carry)}</td><td>{usd(r.net)}</td><td>{r.reason}</td></tr>)}</tbody>
    </table></div>}
  </>;
}
export default function Market(){
  const [id,choose]=useState(0);
  return <>
    <div className="mo-tabs">{paths.map((p,i)=><button key={i} aria-pressed={i===id} onClick={()=>choose(i)}>{p.name}</button>)}</div>
    <Desk key={id} id={id}/>
    <small>Replay only · Each scenario starts with $1,000 in paper cash. Changing scenarios, resetting or leaving clears positions and history. Other traders are simulated.</small>
  </>;
}
