import {readFileSync} from "node:fs";
import {variants} from "../lib/compare.ts";
import {quote,settle} from "../lib/momentum.ts";
import assert from "node:assert/strict";

const data=JSON.parse(readFileSync(process.argv[2],"utf8"));
const results=[];
for(const source of ["YouTube","Twitch","Synthetic"]){
  const paths=data[source].map(run=>run.slice(3).map((_,i)=>variants(run.slice(i,i+4))));
  for(const hold of [1,6]){
    for(const [floor,trim] of [[0,0],[10,0],[0,1]]){
      const models=["base","v2","net"].map(key=>({key,long:0,short:0,longNet:0,shortNet:0,fixed:0,fixedLong:0,worst:Infinity,turnover:0,positiveRuns:0}));
      let pairs=0,runs=0;
      for(const path of paths){
        const totals=models.map(()=>0);
        let count=0;
        for(let i=trim;i+hold<path.length-trim;i+=hold){
          if(!path[i].base || path[i].base*1000<floor)continue;
          count++; pairs++;
          models.forEach((m,j)=>{
            const marks=path.slice(i,i+hold+1).map(x=>quote(x[m.key],0));
            const l=settle(marks,1),s=settle(marks,-1);
            assert.ok(Math.abs(l.net+s.net+2*l.fees)<1e-8);
            m.long+=Number(l.net>0);m.short+=Number(s.net>0);
            m.longNet+=l.net;m.shortNet+=s.net;
            m.fixed+=s.net/marks[0].mark;
            m.fixedLong+=l.net/marks[0].mark;
            m.worst=Math.min(m.worst,s.net/marks[0].mark);
            m.turnover+=marks[0].mark;
            totals[j]+=s.net;
          });
        }
        if(count){
          runs++;
          models.forEach((m,j)=>m.positiveRuns+=Number(totals[j]>0));
        }
      }
      results.push({source,hold,floor,trim,runs,pairs,models:models.map(({key,long,short,longNet,shortNet,fixed,fixedLong,worst,turnover,positiveRuns})=>({
        key,long,short,positiveRuns,
        equalShortBps:pairs?Math.round(10000*fixed/pairs):null,
        equalLongBps:pairs?Math.round(10000*fixedLong/pairs):null,
        worstShortBps:pairs?Math.round(10000*worst):null,
        longBps:turnover?Math.round(10000*longNet/turnover):null,
        shortBps:turnover?Math.round(10000*shortNet/turnover):null
      }))});
    }
  }
}
console.log(JSON.stringify(results,null,2));
