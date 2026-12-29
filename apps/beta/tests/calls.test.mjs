import assert from "node:assert/strict";
import {test} from "node:test";
import {eligible,makeCall,readCalls,resolveCall,validFeed} from "../lib/calls.ts";

const point=(at,viewers=100)=>({at,viewers,session:"32",followers:250,check:"close",secondary:viewers});
const c={login:"example",account:"24",status:"fresh",name:"Example",history:[point(100)]};
const call=makeCall(c,"higher",112);
const feed=(history,asOf=1600)=>({channels:[{...c,history}],asOf});
const first=[point(100),point(400),point(700),point(1000,30)];
test("requires a current live reading checked against a second source",()=>{
 assert.equal(eligible(c,459),true);
 assert.equal(eligible(c,460),false);
 assert.equal(eligible(c,99),false);
 for(const change of [{check:"single"},{check:"diverged"},{viewers:null},{session:null}]){
  assert.throws(()=>makeCall({...c,history:[{...point(100),...change}]},"higher",125));
 }
 assert.equal(eligible({...c,status:"stale"},101),false);
});
test("grades the first eligible check after the actual click and freezes it",()=>{
 assert.equal(resolveCall(call,feed(first,1000)).result,undefined);
 const won=resolveCall(call,feed([...first,point(1300,200),point(1600,20)]));
 assert.equal(won.result,"won");assert.equal(won.final,200);
 assert.deepEqual(resolveCall(won,feed([])),won);
 assert.equal(resolveCall(call,feed([...first,point(1012,100)])).result,"tie");
 assert.equal(resolveCall({...call,side:"lower"},feed([...first,point(1300,101)])).result,"lost");
 assert.equal(resolveCall({...call,side:"lower"},feed([...first,point(1300,99)])).result,"won");
});
test("interruptions and missing observations are never losses",()=>{
 for(const history of [[],first,first.slice(1),[point(100),point(800),point(1100)],
    ...[{session:"99"},{session:null},{check:"single"},{check:"diverged"}].map(x=>[...first,{...point(1300),...x}])]){
   assert.equal(resolveCall(call,feed(history)).result,"void");
 }
 assert.equal(resolveCall(call,feed([...first,point(1490)])).result,"void");
});
test("rejects malformed histories, future samples and duplicate timestamps",()=>{
 assert.deepEqual(readCalls(null),[]);
 assert.deepEqual(readCalls(JSON.stringify([call])),[call]);
 for(const bad of ["{}","no","[{}]",JSON.stringify([{...call,at:-1}])])assert.throws(()=>readCalls(bad));
 assert.equal(validFeed(feed(first)),true);
 assert.equal(validFeed(feed(first,800)),false);
 assert.equal(validFeed(feed([...first,point(1000)])),false);
 assert.equal(validFeed(feed([{...point(1),secondary:null}])),false);
});

import {audienceMove} from "../lib/calls.ts";
test("viewer movement follows matching, continuous broadcast samples",()=>{
 const move=(history,now=1010)=>audienceMove({...c,history},now);
 assert.equal(move(first).delta,-70);
 assert.equal(move(first,1360),null);
 assert.equal(move([...first.slice(0,3),point(1010,150)]).delta,50);
 assert.equal(move([...first.slice(0,3),point(1010,100)]).delta,0);
 assert.equal(move([...first.slice(0,3),{...point(1010,150),secondary:90}]),null);
 assert.equal(move([first[0],...first.slice(2)]),null);
 assert.equal(move(first.slice(1)),null);
 for(const update of [{session:"98"},{check:"single"},{check:"diverged"},{secondary:null}]){
  assert.equal(move([first[0],{...first[1],...update},...first.slice(2)]),null);
 }
});
