"use client";
import {usePathname} from "next/navigation";
import { createContext, createElement, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

export type Point = { date: string; views: number };
export type AttentionMarket = {
  symbol: string;
  name: string;
  article: string;
  sourceUrl: string;
  status: "fresh" | "stale" | "unavailable";
  asOf: string | null;
  views: number | null;
  changePct: number | null;
  series: Point[];
  staleReason?: string | null;
  updatedAt?: string | null;
  checkedAt?: string | null;
};
type Feed = { markets: AttentionMarket[]; updatedAt: string | null };
type State = Feed & { loading: boolean; error: string | null; retry: () => void };
const Context = createContext<State | null>(null);
export function useAttention() {
  const feed = useContext(Context);
  if (!feed) throw Error("AttentionProvider missing");
  return feed;
}

export function AttentionProvider({children}: {children: ReactNode}) {
  const path=usePathname();
  const legacy=!!path&&/^\/(markets|portfolio|replay)(\/|$)/.test(path);
  const [feed, setFeed] = useState<Feed>({ markets: [], updatedAt: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [request, setRequest] = useState(0);
  const retry = useCallback(() => setRequest(n => n + 1), []);

  useEffect(() => {
    if(!legacy)return;
    const controller = new AbortController();
    const reload = () => { if (document.visibilityState === "visible") retry(); };
    const timer = window.setInterval(reload, 180_000);
    document.addEventListener("visibilitychange", reload);
    async function read() {
      try {
        const response = await fetch("/api/attention", {
          cache: "no-store", signal: AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
        });
        if (!response.ok) throw Error();
        const data: Feed = await response.json();
        if (!Array.isArray(data.markets) || !data.markets.length || !data.markets.every(m =>
          /^[A-Z0-9]{1,20}$/.test(m.symbol) && typeof m.name === "string" &&
          m.sourceUrl.startsWith("https://wikimedia.org/api/") && Array.isArray(m.series) &&
          ["fresh", "stale", "unavailable"].includes(m.status) &&
          (m.status === "unavailable" || (m.series.length > 1 && m.series.at(-1)?.date === m.asOf &&
          m.series.at(-1)?.views === m.views && m.series.every(p => Number.isSafeInteger(p.views) && p.views >= 0))))) {
          throw Error();
        }
        if (!controller.signal.aborted) { setFeed(data); setError(null); }
      } catch {
        if (controller.signal.aborted) return;
        setError("Couldn’t refresh creator data. New positions are paused.");
        setFeed(prev => ({ ...prev, markets: prev.markets.map(m =>
          m.status === "fresh" ? { ...m, status: "stale", staleReason: "offline" } : m) }));
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void read();
    return () => {
      controller.abort();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", reload);
    };
  }, [request, retry, legacy]);
  return createElement(Context.Provider, { value: { ...feed, loading, error:legacy?error:null, retry } }, children);
}

export const integer = (v: number | null) => v == null ? "—" : v.toLocaleString("en-US");
export function day(date: string | null, year = false) {
  return date ? new Date(date).toLocaleDateString("en-US", {
    timeZone: "UTC", month: "short", day: "numeric", year: year ? "numeric" : undefined,
  }) : "—";
}
export const percent = (value: number | null) => value == null ? "—" :
  (value > 0 ? "+" : "") + value.toFixed(2) + "%";
export const direction = (value: number | null) => value == null || !value ? "flat" : value > 0 ? "up" : "down";
