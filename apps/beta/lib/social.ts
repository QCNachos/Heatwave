"use client";
import { useEffect, useState } from "react";

type Source = {
  status: "fresh" | "stale" | "unavailable";
  staleReason: string | null;
  sourceUrl: string | null;
};
type Snapshot = Source & { observedAt: string | null; checkedAt: string | null };
type Video = { id: string; title: string; url: string; publishedAt: string;
  views: number | null; likes: number | null; comments: number | null; ratings: number | null };
export const names = {dailymotion:"Dailymotion",peertube:"PeerTube",lemmy:"Lemmy",hackernews:"Hacker News"};
export type Provider = keyof typeof names;
export type Coverage = Snapshot & { count:number|null; examined:number|null; limit:number; windowDays:number;
  latest:{id:string;publishedAt:string;views?:number|null;comments?:number|null;likes?:number|null}[] };
export type SocialCreator = {
  coverage: Record<Provider,Coverage>;
  twitchLogin: string | null;
  symbol: string; name: string;
  mastodon: Snapshot & { tag: string; days: {date: string; uses: number; accounts: number}[] };
  bluesky: Source & { since: string | null; until: string | null; coverageSeconds: number;
    gapCount: number; posts: number | null; authors: number | null;
    daily: {date: string; posts: number; authors: number}[] };
  youtube: Snapshot & { channelId: string | null; channelName: string | null; videos: Video[]; mode: string; observations?: Record<string,[number,number][]> };
  signal: { state: "insufficient" | "single_source" | "disagree" | "confirmed";
    accountChanges: {bluesky?: number; mastodon?: number}; direction: "up" | "down" | "flat" | null;
    minAccounts: number; dates: string[] };
};
type Feed = { community?:boolean; creators: SocialCreator[]; asOf: string };

function valid(c: SocialCreator) {
  return /^[A-Z0-9]{1,20}$/.test(c.symbol) && typeof c.name === "string" &&
    (c.twitchLogin === null || /^[a-z0-9_]{1,30}$/.test(c.twitchLogin)) &&
    [c.mastodon, c.bluesky, c.youtube].every(s => ["fresh","stale","unavailable"].includes(s.status)
      && (!s.sourceUrl || /^https:\/\/(mastodon\.social|bsky\.network|www\.youtube\.com)\//.test(s.sourceUrl))) &&
    (Object.keys(names) as Provider[]).every(k => {
      const r=c.coverage[k];
      return ["fresh","stale","unavailable"].includes(r.status) && (r.count===null || Number.isSafeInteger(r.count))
        && /^https:\/\/(api\.dailymotion\.com|sepiasearch\.org|lemmy\.world|hn\.algolia\.com)\//.test(r.sourceUrl||"")
        && Array.isArray(r.latest) && r.latest.every(i=>/^[a-zA-Z0-9-]{1,40}$/.test(i.id));
    }) &&
    Array.isArray(c.bluesky.daily) && Array.isArray(c.mastodon.days) && Array.isArray(c.signal.dates) &&
    Object.values(c.youtube.observations??{}).every(points=>Array.isArray(points)&&points.length<=25&&
      points.every(([t,n],i)=>Number.isSafeInteger(t)&&t>0&&t<1e11&&(!i||t>points[i-1][0])&&Number.isSafeInteger(n)&&n>=0)) &&
    Array.isArray(c.youtube.videos) && c.youtube.videos.every(v => v.url.startsWith("https://www.youtube.com/watch?v="));
}

export function useSocial() {
  const [data, setData] = useState<Feed>();
  const [failed, setFailed] = useState(false);
  const [request, setRequest] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const refresh = () => {
      if (!document.hidden) setRequest(n => n + 1);
    };
    const interval = setInterval(refresh, 30_000);
    document.addEventListener("visibilitychange", refresh);
    async function read() {
      try {
        const response = await fetch("/api/social", {cache: "no-store",
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(12000)])});
        if (!response.ok) throw Error();
        const next: Feed = await response.json();
        if (!next.creators?.length || !next.creators.every(valid)) throw Error();
        if (!controller.signal.aborted) {
          setData(next);
          setFailed(false);
        }
      } catch {
        if (!controller.signal.aborted) {
          setData(undefined);
          setFailed(true);
        }
      }
    }
    void read();
    return () => {
      controller.abort();
      clearInterval(interval);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [request]);
  return { data, failed, retry: () => setRequest(n => n + 1) };
}

export function uses(c: SocialCreator) {
  const days = c.mastodon.days;
  return days.length ? days.reduce((n, d) => n + d.uses, 0) : null;
}
export const signalTitle = (s: SocialCreator["signal"]) => {
  if (s.state === "confirmed") return s.direction === "up" ? "Attention rising" :
    s.direction === "down" ? "Attention falling" : "Attention steady";
  if (s.state === "single_source") return "One qualifying source";
  return s.state === "disagree" ? "Sources disagree" : "Limited evidence";
};
