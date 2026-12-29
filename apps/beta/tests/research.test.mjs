import {test} from "node:test";
import assert from "node:assert/strict";
import {variants} from "../lib/compare.ts";
import report from "../app/momentum/compare.json" with {type:"json"};

test("rises keep the bonus while alternating bursts cancel",()=>{
  const rising=variants([10000,20000,30000,40000]);
  assert.equal(rising.v2,rising.net);
  const pulse=variants([10000,20000,10000,20000]);
  assert.ok(Math.abs(pulse.net-20)<1e-10);
  assert.ok(pulse.v2>pulse.net);
  assert.throws(()=>variants([1,2,3]));
});
test("paired research results conserve fees in both size conventions",()=>{
  assert.equal(report.length,18);
  for(const row of report){
    assert.ok(row.pairs>=row.runs && row.runs>0);
    assert.equal(row.models.length,3);
    for(const m of row.models){
      assert.ok(m.long+m.short<=row.pairs);
      assert.ok(m.worstShortBps<=m.equalShortBps);
      assert.ok(m.longBps+m.shortBps<0);
      assert.ok(m.equalShortBps+m.equalLongBps<0);
    }
  }
});
