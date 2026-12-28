// Keep identifiers as strings. A JavaScript number could silently round an X post ID.
export const CSV_LIMIT = 2 * 1024 * 1024;
const POST_LIMIT = 1_000;

const aliases = {
  id: ["id", "post id", "tweet id", "status id"],
  link: ["permalink", "post permalink", "tweet permalink", "post link", "tweet link", "post url", "tweet url"],
  Impressions: ["impressions", "impression count", "post impressions"],
  Views: ["views", "view count", "post views"],
  Likes: ["likes", "like count", "favorites", "favourites"],
  Replies: ["replies", "reply count"],
  Reposts: ["reposts", "retweets", "repost count", "retweet count"],
  Quotes: ["quotes", "quote tweets", "quote count"],
  Bookmarks: ["bookmarks", "bookmark count"],
  Shares: ["shares", "share count"],
  Engagements: ["engagements", "total engagements"],
} as const;
type Column = keyof typeof aliases;
type Metric = Exclude<Column, "id" | "link">;
export type XPost = { id: string; metrics: Partial<Record<Metric, number>> };

function records(input: string) {
  if (input.length > CSV_LIMIT || new TextEncoder().encode(input).length > CSV_LIMIT)
    throw Error("Choose a CSV up to 2 MiB.");
  if (input.includes("\0")) throw Error("Use a UTF-8 CSV file.");
  const text = input.replace(/^\uFEFF/, "");
  const rows: string[][] = [];
  let row: string[] = [], field = "", quoted = false, closed = false;
  // The first delimiter outside a quoted field defines the separator for the file.
  let delimiter = "";
  for (let i = 0; i <= text.length; i++) {
    const ch = text[i] ?? "\n";
    if (quoted) {
      if (ch !== '"') field += ch;
      else if (text[i+1] === '"') { field += '"'; i++; }
      else { quoted = false; closed = true; }
      continue;
    }
    if (!delimiter && [",", ";", "\t"].includes(ch)) delimiter = ch;
    if (ch === delimiter || ch === "\n" || ch === "\r") {
      row.push(field.trim());
      if (row.length > 128) throw Error("The CSV has too many columns.");
      field = "";
      closed = false;
      if (ch === delimiter) continue;
      if (row.length > 1 || row[0]) rows.push(row);
      if (rows.length > POST_LIMIT + 1) throw Error("Choose a file with up to 1,000 posts.");
      row = [];
      if (ch === "\r" && text[i+1] === "\n") i++;
    } else if (ch === '"' && !field && !closed) quoted = true;
    else if (closed || ch === '"') throw Error("Check the quoting in the CSV.");
    else field += ch;
  }
  if (quoted) throw Error("Close the unfinished quote in the CSV.");
  return rows;
}

function count(value: string, line: number): number {
  // Some legacy analytics exports serialize integer counts with a .0 suffix.
  if (/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.0+)?$/.test(value)) {
    const n = Number(value.replaceAll(",", ""));
    if (Number.isSafeInteger(n)) return n;
  }
  throw Error(`Row ${line} has an invalid count. Use whole numbers.`);
}

function postId(raw: string, url: string, line: number) {
  // Never render an imported URL. Even valid query strings are dropped.
  const linked = /^https:\/\/(?:(?:www|mobile)\.)?(?:twitter|x)\.com\/(?:[a-z0-9_]{1,15}|i\/web)\/status\/([1-9]\d{0,19})\/?(?:[?#][^\s<>]*)?$/i.exec(url)?.[1];
  const id = raw || linked;
  if (!id || !/^[1-9]\d{0,19}$/.test(id) || BigInt(id) > 18446744073709551615n ||
      (url && linked !== id)) throw Error(`Check the post ID and permalink in row ${line}.`);
  return id;
}

export function parseXPosts(input: string): XPost[] {
  const [headers, ...rows] = records(input);
  if (!headers || !rows.length) throw Error("Include a header and at least one post.");
  const columns = new Map<Column, number>();
  const adReport = headers.some(header => /^(campaign|ad group|line item)([ _-]|$)/i.test(header));
  headers.forEach((header, i) => {
    const normalized = header.toLowerCase().replace(/[\s_-]+/g, "");
    const field = (Object.keys(aliases) as Column[]).find(key =>
      aliases[key].some(alias => alias.replaceAll(" ", "") === normalized)
    );
    if (!field || (adReport && normalized === "id")) return;
    if (columns.has(field)) throw Error("Remove duplicate post or metric columns.");
    columns.set(field, i);
  });
  if ((!columns.has("id") && !columns.has("link")) ||
      (!columns.has("Impressions") && !columns.has("Views")))
    throw Error("Include a post ID or permalink and an Impressions or Views column.");
  const seen = new Set<string>();
  return rows.map((row, i) => {
    const line = i + 2;
    if (row.length !== headers.length) throw Error(`Check the number of columns in row ${line}.`);
    const rawId = row[columns.get("id") ?? -1] ?? "";
    const permalink = row[columns.get("link") ?? -1] ?? "";
    const id = postId(rawId, permalink, line);
    if (seen.has(id)) throw Error(`Duplicate post in row ${line}. Include one row per post.`);
    seen.add(id);
    const metrics: XPost["metrics"] = {};
    for (const [field, index] of columns) {
      if (field !== "id" && field !== "link" && row[index]) metrics[field] = count(row[index], line);
    }
    if (metrics.Impressions == null && metrics.Views == null)
      throw Error(`Add an impression or view count in row ${line}.`);
    return { id, metrics };
  });
}
