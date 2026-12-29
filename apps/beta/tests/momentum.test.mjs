import {test} from "node:test";
import assert from "node:assert/strict";
import {gains,momentum,quote,funding,settle} from "../lib/momentum.ts";
const index=hours=>momentum([{weight:100,hours}]).index;
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-10);

test("a plateau outlasts growth before bonus rolls away",()=>{
  const h=[10,10,10,10,20,30,40,45,45,45,45].map(x=>x*1000);
  const path=h.slice(3).map((_,i)=>index(h.slice(i,i+4)));
  assert.deepEqual(path.map(x=>+x.toFixed(2)),[10,16.67,26.67,40,46.67,48.33,46.67,45]);
  path.forEach((v,i)=>near(index(h.slice(i,i+4).map(x=>x*10)),v*10));
  assert.equal(index([0,0,0,0]),0);
});
test("counter resets, gaps and incomplete weights fail closed",()=>{
  for(const c of [[1,2,3,1,4],[1,2,3,4],[1,null,2,3,4],[0,1,2,3,4.5]])assert.equal(gains(c),null);
  for(const h of [[1,2,NaN,3],[1,2,-1,3],[1,2,3],Array(4)])
    assert.equal(momentum([{weight:100,hours:h}]),null);
  const hours=gains([0,10000,30000,60000,100000]);
  for(const weight of [0,90,101,60.5])assert.equal(momentum([{hours,weight}]),null);
  assert.equal(momentum([{hours,weight:60},{hours:[],weight:40}]),null);
  const r=momentum([{hours,weight:60},{hours:Array(4).fill(5000),weight:35},{hours:Array(4).fill(2000),weight:5}]);
  near(r.index,25.85);
  assert.deepEqual(r.parts.map(p=>p.points),[24,1.75,.1]);
});
test("both sides conserve transfers, funding uses opening premium only",()=>{
  for(const p of [-100,-40,0,40,100]){
    const a=quote(100,p),b=quote(120,-p);
    near(funding(a),Math.sign(p)*Math.min(Math.abs(p)/16000,.005));
    const l=settle([a,b],1),s=settle([a,b],-1);
    near(l.net+s.net,-2*(a.mark+b.mark)*.00025);
    near(l.carry,-a.mark*funding(a));
    near(l.carry,-s.carry);
  }
  near(settle([quote(100,40),quote(100,0)],1).carry,-.255);
  assert.ok(settle([quote(100,100),quote(101,-100)],-1).net>0);
});
test("six hour expiry and empty markets",()=>{
  const q=quote(10,40),z=quote(0,0);
  near(settle(Array(7).fill(q),1).carry,-6*q.mark*.0025);
  assert.throws(()=>settle(Array(8).fill(q),1));
  assert.throws(()=>settle([z,q],-1));
  assert.equal(settle([q,z],1).move,-q.mark);
  assert.throws(()=>quote(1,101));
});
