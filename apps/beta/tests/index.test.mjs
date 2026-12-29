import {test} from "node:test";
import assert from "node:assert/strict";
import {level,parseCount,formatLevel,quote} from "../lib/creatorIndex.ts";
test("index uses equal weights regardless of counter size",()=>{
 assert.equal(level([{start:10000,end:12000},{start:100000,end:110000}]),115);
 assert.equal(level([{start:50,end:0}]),0);
 assert.equal(level([{start:100,end:100},{start:20,end:16}]),90);
 assert.equal(formatLevel(level([{start:11243,end:11252}])),"100.08");
});
test("an invalid leg blocks the whole result",()=>{
 for(const n of [0,null,-1,Infinity,NaN,1.2,1e22])assert.equal(level([{start:1,end:2},{start:n,end:2}]),null);
 assert.equal(level([]),null);
 assert.equal(parseCount("12,345"),12345);
 for(const s of ["1k","-1","","1,00","2e4"])assert.ok(Number.isNaN(parseCount(s)));
});
test("live quote requires uninterrupted matching observations",()=>{
 const p=(at,n)=>({at,session:"22",viewers:n,secondary:n,check:"close"});
 const c={status:"fresh",history:[p(100,100),p(400,108),p(700,115),p(1000,120)]};
 assert.equal(quote(c,1000).score,120);
 assert.equal(quote(c,1360).score,null);
 assert.equal(quote({...c,status:"stale"},1000).score,null);
 c.history[0]=p(100,0);
 assert.equal(quote(c,1000).score,null);
 c.history[0]=p(100,100);
 c.history[3].secondary=95;
 assert.equal(quote(c,1000).score,null);
});

test("replay the December 29 four-sample Twitch checks",()=>{
 const replay=(session,times,counts)=>{
   const history=times.map((at,i)=>({at,session,check:"close",viewers:counts[i],secondary:counts[i]}));
   return quote({status:"fresh",history},times.at(-1)+1);
 };
 const summit=replay("320428511063",[1798523237,1798523546,1798523854,1798524162],[11243,11243,11774,11252]);
 assert.equal(formatLevel(summit.score),"100.08");
 assert.equal(summit.change.seconds,925);
 const caseoh=replay("321807113950",[1798523234,1798523542,1798523853,1798524161],Array(4).fill(63887));
 assert.equal(caseoh.score,100);
});
