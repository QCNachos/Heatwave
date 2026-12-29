import {readFileSync} from "node:fs";
import {series,enter,initial,advance,exit} from "../lib/v4.ts";
import assert from "node:assert/strict";

const runs=JSON.parse(readFileSync(process.argv[2],"utf8"));
const report=[];
for(const source of ["Twitch","YouTube","Synthetic"]){
  let changes=0,reversals=0;
  const stats=["v3","index"].map(key=>({key,same:0,turn:0,move:0}));
  const trades=["active","open"].flatMap(policy=>[1,-1].map(side=>({
    policy,side,orders:0,wins:0,lossCaps:0,gainCaps:0,net:0
  })));
  for(const run of runs[source]){
    const path=series(run);
    const frames=path.map(p=>({index:p.index,flow:0}));
    for(let i=1;i<path.length;i++){
      const a=path[i-1],b=path[i];
      const diff=b.activity-a.activity;
      if(diff){
        changes++;
        const flip=diff*(a.activity-run[i+1]/1000)<0;
        if(flip)reversals++;
        for(const stat of stats){
          const delta=b[stat.key]-a[stat.key];
          stat.same+=Number(delta*diff>0);
          stat.turn+=Number(flip&&delta*diff>0);
          stat.move+=Math.abs(delta);
        }
      }
      if(a.index===0)continue;
      for(const t of trades){
        if(t.policy==="active"&&a.index===a.floor)continue;
        let s=advance(enter({...initial(),hour:i-1},frames,t.side,100),frames);
        if(s.ticket)s=exit(s,frames);
        const p=s.history[0];
        assert.ok(s.cash>=0&&s.vault>=0&&Math.abs(s.cash+s.vault-11000)<1e-7);
        t.orders++;t.wins+=Number(p.net>0);t.net+=p.net;
        t.lossCaps+=Number(p.net===-100);t.gainCaps+=Number(p.net===100);
      }
    }
  }
  report.push({source,changes,reversals,stats,trades});
}
console.log(JSON.stringify({report,month:runs.Synthetic[0].slice(0,720)},null,2));
