import assert from "node:assert/strict";
import { test } from "node:test";
import { CSV_LIMIT, parseXPosts } from "../lib/x-import.ts";

const id = "1951234567890123456";

test("legacy Twitter CSV preserves IDs and zeroes and discards text, dates and tracking links", () => {
  const csv = '\uFEFF"Tweet id","Tweet permalink","Tweet text","time",impressions,likes,retweets,replies,engagements,engagement rate\r\n'
    + `"${id}","https://twitter.com/creator/status/${id}?s=20","Hello, ""world""\r\nmore text",2026-01-04,"1,234",0.0,2,,4,0.003\r\n`;
  assert.deepEqual(parseXPosts(csv), [
    { id, metrics: { Impressions: 1234, Likes: 0, Reposts: 2, Engagements: 4 } },
  ]);
});

test("modern X CSV keeps impressions and views distinct for each post", () => {
  assert.deepEqual(parseXPosts(
    "Post ID,Post Link,Impressions,Views,Reposts,Replies,Quotes,Bookmarks,Shares\n" +
    "42,https://x.com/i/status/42,0,1,,3,4,5,6\n" +
    ",https://x.com/i/web/status/43/,24,,,,,,\n\n" +
    "44,,,0,,,,,",
  ), [
    { id: "42", metrics: { Impressions: 0, Views: 1, Replies: 3, Quotes: 4, Bookmarks: 5, Shares: 6 } },
    { id: "43", metrics: { Impressions: 24 } },
    { id: "44", metrics: { Views: 0 } },
  ]);
});

test("accepts common delimiters, equivalent headers and link-only exports", () => {
  assert.deepEqual(parseXPosts(" post_id ; View Count ; LIKE-COUNT\r15;1,200;5"), [
    { id: "15", metrics: { Views: 1200, Likes: 5 } },
  ]);
  assert.deepEqual(parseXPosts("Permalink\tImpressions\nhttps://mobile.twitter.com/test_9/status/99#post\t120"), [
    { id: "99", metrics: { Impressions: 120 } },
  ]);
});

test("rejects duplicate posts, conflicting identifiers and ambiguous columns", () => {
  assert.throws(() => parseXPosts("id,permalink,views\n1,,4\n,https://x.com/a/status/1,5"), /Duplicate post/);
  assert.throws(() => parseXPosts("id,permalink,views\n1,https://x.com/c/status/2,4"), /permalink/);
  assert.throws(() => parseXPosts("id,views,View count\n1,1,2"), /duplicate/);
  assert.throws(() => parseXPosts("id,post id,likes,views\n1,1,2,3"), /duplicate/);
});

test("rejects summaries, files without counts and missing post identities", () => {
  for (const csv of ["", "id,views\n", "Date,Impressions\n2026-01-01,44",
    "Campaign,ID,Impressions\na,15,5", "id,likes\n15,5", "id,views\n,23",
    "id,views,impressions\n1,,", "post id,video views\n1,4"]) {
    assert.throws(() => parseXPosts(csv));
  }
});

test("rejects untrusted hosts, userinfo, arbitrary paths and links with invalid schemes", () => {
  for (const url of ["http://x.com/test/status/56", "javascript:alert(1)", "//x.com/test/status/56",
    "https://x.com@evil.example/test/status/56", "https://evil.example@x.com/test/status/56",
    "https://x.com.example/test/status/56", "https://x.com/test/status/56/extra",
    "https://x.com/test/status/001", "https://x.com/test/status/X"]) {
    assert.throws(() => parseXPosts(`Post URL,Views\n${url},1`), /permalink/);
  }
});

test("rejects rounded or invalid IDs, unsafe numeric counts and formulas", () => {
  for (const invalid of ["1.0", "0", "-3", "18446744073709551616", "1.901E+18", "=1+2", "01"]) {
    assert.throws(() => parseXPosts(`id,views\n${invalid},3`), /post ID/);
  }
  for (const invalid of ["-1", "1.5", "1e6", "NaN", "1,2", "0x40", "=1+2", "9007199254740992"]) {
    assert.throws(() => parseXPosts(`id,views,likes\n1,3,"${invalid}"`), /invalid count/);
  }
});

test("rejects malformed quoting, mismatched widths and binary data", () => {
  for (const row of ['1,"2', '1,2"', '1,"2"3', "1,2,3", "1", "1,2\0"]) {
    assert.throws(() => parseXPosts("id,views\n" + row));
  }
});

test("enforces file size in bytes, post count and column limits", () => {
  assert.throws(() => parseXPosts("id,views,text\n1,2," + "é".repeat(CSV_LIMIT / 2)), /2 MiB/);
  const rows = Array.from({ length: 1000 }, (_, i) => (i + 1) + ",2").join("\n");
  assert.equal(parseXPosts("id,views\n" + rows).length, 1000);
  assert.throws(() => parseXPosts("id,views\n" + rows + "\n1001,2"), /1,000/);
  assert.throws(() => parseXPosts("id,views" + ",extra".repeat(127)), /columns/);
});
