"use client";
import {useState,useEffect} from "react";
import {level,parseCount,formatLevel} from "@/lib/creatorIndex";

const sources=["Twitch","YouTube","TikTok","Instagram","Facebook"];
const channels=[
  ["Kai Cenat","kaicenat","UCoEmptob-eEGKk18c2VplJg"],
  ["IShowSpeed","ishowspeed","UCWsDFcIhY2DBi3GB5uykGXA"],
  ["Adin Ross","adinross","UCey-eDTR5J6xU6pZ2f4guoA"],
  ["Duke Dennis","duke","UCO_RC-EuZVTkxm5e8ek1zvA"]
];
const defaults=[["10000","12000"],["100000","110000"],["",""],["",""],["",""]];
export default function Calculator(){
  const [creator,choose]=useState(0);
  const [,login,channel]=channels[creator];
  const [deadline,lock]=useState(0);
  const [now,tick]=useState(0);
  useEffect(()=>{
    if(!deadline)return;
    const interval=setInterval(()=>tick(Date.now()),1000);
    return ()=>clearInterval(interval);
  },[deadline]);
  const left=Math.max(0,Math.ceil((deadline-now)/1000));
  const [values,setValues]=useState(defaults);
  const [selected,setSelected]=useState([true,true,false,false,false]);
  const pairs=values.map(([a,b])=>({start:parseCount(a),end:parseCount(b)}));
  const active=pairs.filter((_,i)=>selected[i]);
  const total=level(active);
  const ready=active.length>0&&active.every(p=>Number.isSafeInteger(p.start)&&p.start>0);
  function start(){
    const t=Date.now();
    tick(t);lock(t+900000);
    setValues(values.map(([v])=>[v,""]));
  }
  return <section id="calculator" className="panel calculator">
    <div className="ix-line"><h2>Check the math</h2><button className="accent" onClick={()=>{lock(0);setValues(defaults);setSelected([true,true,false,false,false])}}>Reset example</button></div>
    <p>Private calculator · Start with the example or type your own counts. Select the platforms first and keep the same selection for the whole comparison.</p>
    <details className="ix-manual">
      <summary>Check a creator in two tabs</summary>
      <p>Choose a creator or open your own channels. Pick one video and one live broadcast. If the creator is offline, skip Twitch before starting.</p>
      <select aria-label="Creator links" disabled={!!deadline} value={creator} onChange={e=>choose(Number(e.target.value))}>
        {channels.map(([name],i)=><option key={name} value={i}>{name}</option>)}
      </select>
      <div className="ix-links">
        <a href={"https://www.twitch.tv/"+login} target="_blank" rel="noreferrer">Open Twitch ↗</a>
        <a href={"https://www.youtube.com/channel/"+channel+"/videos"} target="_blank" rel="noreferrer">Open YouTube ↗</a>
      </div>
      <p>Enter your starting counts below. The optional timer clears the example end counts and locks your starting values for comparison. Keep this page open.</p>
    </details>
    <div className="ix-switches">{sources.map((name,i)=>
      <button disabled={!!deadline} key={name} aria-pressed={selected[i]} onClick={()=>setSelected(selected.map((v,j)=>i===j?!v:v))}>{name}</button>)}</div>
    {active.length>0&&<div className="ix-inputs ix-labels"><span>Platform</span><span>Start</span><span>End</span><span>Points</span></div>}
    {sources.map((source,i)=>{
      if(!selected[i])return null;
      const n=level([pairs[i]]);
      return <div key={source} className="ix-inputs">
        <strong>{source}</strong>
        {values[i].map((value,j)=><input key={j} type="text" disabled={!!deadline&&(j===0||left>0)} inputMode="numeric" autoComplete="off" maxLength={19}
          aria-label={source+(j?" end":" start")} placeholder={j?"End":"Start"} value={value}
          onChange={e=>setValues(values.map((v,k)=>i===k?v.map((x,h)=>h===j?e.target.value:x):v))}/>)}
        <span>{n===null?"—":formatLevel(n)}</span>
      </div>
    })}
    <div className="ix-timer">
      {deadline?<><span>{left?"Check again in "+Math.floor(left/60)+":"+String(left%60).padStart(2,"0"):"Refresh both pages and enter the end counts."}</span>
        <button onClick={()=>lock(0)}>Unlock</button></>:
        <button disabled={!ready} onClick={start}>Lock start &amp; time 15 minutes</button>}
    </div>
    <div className="ix-answer" aria-live="polite">
      {left>0?<p>Waiting for the end of your window. Leaving this page clears the timer.</p>:total===null?<p>{active.length?"Fill every selected row with whole counts. Start above zero. Enter zero only for a confirmed zero.":"Choose at least one platform."}</p>:<>
        <div><small>Your index</small><strong>{formatLevel(total)}</strong></div>
        <div>{active.length===1?"One platform":active.length+" equal parts"}<br/>
          <b className={total<100?"down":"up"}>{total>100?"+":""}{formatLevel(total-100)}% vs start</b></div>
      </>}
    </div>
    <p>Use concurrent viewers for Twitch and the same video’s cumulative views for each video platform. Choose the same creator and time window. Rounded counts give an estimate. We average before rounding to two decimals.</p>
    <p>These numbers stay in this tab. A personal comparison never changes the public board or a call.</p>
  </section>;
}
