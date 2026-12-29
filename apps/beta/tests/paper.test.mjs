import assert from "node:assert/strict";
import { test } from "node:test";
import {
  STARTING_CASH, closeOrder, fee, maxStake, parseStake, placeOrder, quote, readBook, returns,
} from "../lib/paper.ts";

const day = 86_400_000;
const now = Date.parse("2026-10-15T00:00Z");
const feed = { symbol: "KAI", status: "fresh", views: 5_000, asOf: "2026-10-14" };
const up = { ...feed, views: 6_000, asOf: "2026-10-15" };
const long = placeOrder(null, feed, "long", 100_000, now);

test("exact hundredths of a credit and maximum stake including entry fee", () => {
  assert.equal(parseStake("10,25"), 1025);
  assert.equal(parseStake(" 50.3 "), 5030);
  assert.equal(parseStake("10000"), STARTING_CASH);
  for (const bad of ["-1", "0.20", "1.234", "0x80", "1e3", "10000.01", "10a", "", " "])
    assert.equal(parseStake(bad), null);
  for (let cash = 1; cash <= STARTING_CASH + 500; cash++) {
    const max = maxStake(cash);
    if (max + fee(max) > cash || (max < STARTING_CASH && max + 1 + fee(max + 1) <= cash)) {
      assert.fail(`Invalid maximum for ${cash} cents`);
    }
  }
  assert.throws(() => placeOrder(null, feed, "short", STARTING_CASH, now), /Insufficient/);
});

test("reconstructing individual browser histories and net returns from fills", () => {
  const first = readBook(long);
  assert.equal(first.cash, 899_975);
  assert.equal(readBook(null).cash, STARTING_CASH);
  assert.deepEqual(returns(first.open[0], up.views), { payout: 119_975, net: 19_950 });
  const both = placeOrder(long, feed, "short", 100_000, now);
  const closed = closeOrder(closeOrder(both, up, 1, false, now + day), up, 2, false, now + day);
  const book = readBook(closed);
  assert.deepEqual(book.closed.map((p) => p.net), [-20_050, 19_950]);
  assert.equal(book.cash, STARTING_CASH - 100);
  assert.equal(book.realized, -100);
  assert.equal(book.open.length, 0);
  assert.throws(() => closeOrder(closed, up, 1, false, now + day), /no longer open/);
});

test("half-cent moves round symmetrically in either direction", () => {
  const position = readBook(placeOrder(null, feed, "long", 2_500, now)).open[0];
  assert.equal(returns(position, 5_101).net, 51 - 2);
  assert.equal(returns({ ...position, side: "short" }, 5_101).net, -51 - 2);
});

test("a short loss never consumes more than stake and opening fee", () => {
  const short = placeOrder(null, feed, "short", 100_000, now);
  const closed = closeOrder(short, { ...up, views: 20_000 }, 1, false, now + day);
  assert.equal(readBook(closed).cash, STARTING_CASH - 100_025);
  assert.equal(readBook(closed).realized, -100_025);
});

test("freshness uses complete UTC days and blocks future, unavailable, and zero prints", () => {
  assert.equal(quote(feed, undefined, now + day).stale, false);
  const cached = { ...feed, updatedAt: new Date(now).toISOString() };
  assert.equal(quote(cached, undefined, now + day / 2).stale, false);
  assert.throws(() => placeOrder(null, cached, "long", 100, now + day / 2 + 1), /fresh/);
  assert.equal(quote(feed, undefined, now + 2 * day).stale, true);
  assert.throws(() => placeOrder(null, feed, "long", 100, now + 2 * day), /fresh/);
  for (const override of [
    { status: "unavailable" }, { asOf: null }, { asOf: "2026-10-15" }, { asOf: "2026-02-31" },
    { views: 0 }, { views: -1 }, { views: null }, { views: 1.5 }, { views: 1_000_000_001 },
  ]) {
    const bad = { ...feed, ...override };
    assert.throws(() => placeOrder(null, bad, "long", 100, now), /fresh/);
    assert.throws(() => closeOrder(long, bad, 1, true, now));
  }
});

test("stale closing needs explicit consent, same symbol and a mark at least as recent as entry", () => {
  const stale = { ...up, status: "stale" };
  assert.throws(() => placeOrder(null, stale, "long", 100, now + day), /fresh/);
  assert.throws(() => closeOrder(long, stale, 1, false, now + day));
  assert.throws(() => closeOrder(long, { ...stale, symbol: "RAIN" }, 1, true, now + day));
  assert.throws(() => closeOrder(long, { ...stale, asOf: "2026-10-12" }, 1, true, now + day));
  assert.equal(readBook(closeOrder(long, stale, 1, true, now + day)).realized, 19_950);
});

test("reject corrupt storage, forged credits, duplicate closures, and overdrafts", () => {
  const [entry] = JSON.parse(long);
  const closed = JSON.parse(closeOrder(long, up, 1, false, now + day));
  for (const invalid of [
    "not json", '{"cash":2000000}', "[null]", "[1]", JSON.stringify([...closed, closed[1]]),
    JSON.stringify(Array(10).fill(entry)),
    ...[{ side: "evil" }, { symbol: "<x>" }, { stake: -500 }, { stake: 101.5 }, { at: 0 },
      { views: 0 }, { views: "100" }, { asOf: "2020-01-01" }].map((override) => JSON.stringify([{ ...entry, ...override }])),
  ]) assert.throws(() => readBook(invalid), /invalid/);
});
