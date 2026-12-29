"use client";

import { useRef, useState, type ChangeEvent } from "react";
import { ArrowUpRight, FileSpreadsheet } from "lucide-react";
import { CSV_LIMIT, parseXPosts, type XPost } from "@/lib/x-import";

const PAGE_SIZE = 5;

export function XImport() {
  const fileInput = useRef<HTMLInputElement>(null);
  const [posts, setPosts] = useState<XPost[]>([]);
  const [page, setPage] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const start = page * PAGE_SIZE;

  function clear() {
    setPosts([]);
    setPage(0);
    setError("");
  }

  async function load(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    clear();
    if (!file.name.toLowerCase().endsWith(".csv") || file.size > CSV_LIMIT) {
      setError("Choose a CSV file up to 2 MiB.");
      return;
    }
    setBusy(true);
    try {
      const text = new TextDecoder("utf-8", {fatal: true}).decode(await file.arrayBuffer());
      try { setPosts(parseXPosts(text)); }
      catch (e) { setError(e instanceof Error ? e.message : "Check your CSV format."); }
    } catch {
      setError("Couldn’t read that file. Save it as a UTF-8 CSV and try again.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="x-import">
    <p className="x-note">Choose a CSV you have permission to use. Include a post ID or permalink and an Impressions or Views column. Up to 1,000 posts and 2 MiB.</p>
    <div className="x-controls">
      <input ref={fileInput} type="file" accept=".csv,text/csv" hidden onChange={load} aria-label="X post CSV"/>
      <button type="button" className="secondary" disabled={busy} onClick={() => fileInput.current?.click()}>
        <FileSpreadsheet size={16}/>{busy ? "Reading…" : "Import X CSV"}
      </button>
      {(posts.length > 0 || error) && <button type="button" className="secondary" onClick={clear}>Clear</button>}
    </div>
    <p className="x-note">Only this tab reads the file. Heatwave never uploads or saves it. Imported counts are unverified and have no effect on trading.</p>
    {error && <p className="warning" role="alert">{error}</p>}
    {posts.length > 0 && <div className="x-results">
      <p className="hint" role="status">Unverified · Posts {start+1}–{Math.min(start+PAGE_SIZE,posts.length)} of {posts.length}</p>
      {posts.slice(start,start+PAGE_SIZE).map(post => <article key={post.id} className="x-post">
        <a href={"https://x.com/i/status/" + post.id} target="_blank" rel="noopener noreferrer">
          Post {post.id} <ArrowUpRight size={15}/>
        </a>
        <dl>{Object.entries(post.metrics).map(([key, n]) =>
          <div key={key}><dt>{key}</dt><dd>{n.toLocaleString("en-US")}</dd></div>
        )}</dl>
      </article>)}
      {posts.length > PAGE_SIZE && <div className="x-controls">
        <button className="secondary" type="button" disabled={!page} onClick={() => setPage(page-1)}>Previous</button>
        <button className="secondary" type="button" disabled={start+PAGE_SIZE >= posts.length} onClick={() => setPage(page+1)}>Next</button>
      </div>}
    </div>}
  </div>;
}
