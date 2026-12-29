import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {momentum,quote,settle} from '../lib/momentum.ts';

const data=JSON.parse(readFileSync(process.argv[2],'utf8'));
const report=[];
for(const [source,runs] of Object.entries(data)){
  for(const hold of [1,6]){
    for(const pressure of [0,40,-40]){
      let pairs=0, longWins=0,shortWins=0,paused=0,signalWins=0, signals=0;
      for(const run of runs){
        const path=run.slice(3).map((_,i)=>quote(momentum([{weight:100,hours:run.slice(i,i+4)}]).index,pressure));
        for(let i=0;i+hold<path.length;i++){
          const slice=path.slice(i,i+hold+1);
          if(slice[0].index===0){ paused++; continue; }
          const long=settle(slice,1),short=settle(slice,-1);
          assert.equal(long.move+short.move,0);
          assert.equal(long.carry+short.carry,0);
          assert.ok(Math.abs(long.net+short.net+2*long.fees)<1e-8);
          pairs++;
          longWins+=Number(long.net>0);
          shortWins+=Number(short.net>0);
          const change=run[i+3]-run[i+2];
          if(change!==0){
            signals++;
            signalWins+=Number((change>0?long:short).net>0);
          }
        }
      }
      report.push({source,hold,pressure,runs:runs.length,pairs,paused,longWins,shortWins,signals,signalWins});
    }
  }
}
for(const source of ["YouTube","Twitch"]){
  const series=data[source].find(r=>r.length>=13 && r.slice(0,13).every(v=>v>0));
  report.find(r=>r.source===source).sample=series.slice(0,13);
}
console.log(JSON.stringify(report,null,2));
