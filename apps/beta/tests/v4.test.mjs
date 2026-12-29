import {test} from "node:test";
import assert from "node:assert/strict";
import {series,book,initial,advance,enter,exit,close,LIFE} from "../lib/v4.ts";

const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-7,x+" ≠ "+y);
const frames=(...values)=>values.map(index=>({index,flow:0}));
function balance(s){
  near(s.cash+s.vault+2*(s.ticket?.stake??0),11000);
  assert.ok(s.cash>=0&&s.vault>=0);
}
test("breakout, plateau, drop and floor are causal and proportional",()=>{
  const input=[10,10,10,10,40,40,40,0,0].map(n=>n*1000);
  const path=series(input);
  assert.deepEqual(path.map(x=>x.index),[10,47.5,47.5,40,9,8.1]);
  for(let i=0;i<path.length;i++){
    near(series(input.slice(0,i+4)).at(-1).index,path[i].index);
    near(series(input.map(n=>n*10))[i].index,path[i].index*10);
  }
  for(const h of [[1,2,3,NaN],[1,2,3,-1],[1,2,3,null],Array(4)])
    assert.throws(()=>series(h));
});
test("round trip pays fees, never profits from own price impact",()=>{
  for(const side of [1,-1]){
    const tape=frames(100,100);
    const a=enter(initial(),tape,side,1000);
    balance(a);
    near(a.ticket.entry,100+side*2.5);
    near(book(100,0,a.ticket).mark,100+side*5);
    assert.throws(()=>enter(a,tape,side,100));
    const b=exit(a,tape);
    near(b.history[0].net,-.5);
    balance(b);
  }
});
test("opening mark funds the interval with the correct sign",()=>{
  for(const flow of [100,-100])for(const side of [1,-1]){
    const tape=[{index:100,flow},...frames(100,100)];
    const a=enter(initial(),tape,side,100);
    const b=advance(a,tape);
    assert.equal(Math.sign(b.ticket.carry),-Math.sign(flow)*side);
    near(Math.abs(b.ticket.carry),100*book(100,flow,a.ticket).mark/a.ticket.entry*.005);
    balance(b);
  }
});
test("both parties can afford the payoff through gaps, skips stop at first cap",()=>{
  for(const side of [1,-1])for(const jump of [10,100,500,10000]){
    const tape=frames(1,jump,1,1);
    const s=advance(enter(initial(),tape,side,1000),tape,3);
    balance(s);
    assert.equal(s.hour,1);
    assert.equal(s.ticket,null);
    assert.equal(s.history[0].net,side*1000);
  }
});
test("three-week expiry and shorter tape boundary return both reserves",()=>{
  for(const n of [48,LIFE+200]){
    const tape=frames(...Array(n).fill(10));
    const s=advance(enter(initial(),tape,-1,10),tape,n);
    assert.equal(s.history[0].reason,n===48?"Replay end":"21 days");
    assert.equal(s.hour,Math.min(n-1,LIFE));
    balance(s);
  }
});
test("cannot overdraw, enter on a floor, or settle a stale quote",()=>{
  const tape=frames(10,20);
  for(const stake of [0,1001,NaN,1.5])assert.throws(()=>enter(initial(),tape,1,stake));
  assert.throws(()=>enter({...initial(),vault:5},tape,1,10));
  const s=enter(initial(),tape,1,10);
  assert.throws(()=>close(s.ticket,NaN,0));
  tape[0].floorOnly=true;
  assert.throws(()=>enter(initial(),tape,1,10));
  assert.throws(()=>enter({...initial(),hour:1},tape,1,10));
});
test("multiple tickets on a changing tape conserve the closed system",()=>{
  const tape=Array.from({length:600},(_,i)=>({index:2**(5*Math.sin(i*.8)),flow:85*Math.sin(i)}));
  let s=initial();
  for(let i=0;i<500;i++){
    const live=enter(s,tape,i%2?1:-1,1);
    balance(live);
    s=advance(live,tape);
    if(s.ticket)s=exit(s,tape);
    balance(s);
  }
  assert.equal(s.history.length,500);
});
