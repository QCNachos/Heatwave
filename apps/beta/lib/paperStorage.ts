"use client";

import { useMemo, useSyncExternalStore } from "react";
import { readBook } from "./paper";

const KEY = "heatwave.paper.v1";
const BLOCKED = Symbol("unavailable");

function snapshot() {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return BLOCKED;
  }
}

function subscribe(listener: () => void) {
  window.addEventListener("storage", listener);
  window.addEventListener(KEY, listener);
  return () => {
    window.removeEventListener("storage", listener);
    window.removeEventListener(KEY, listener);
  };
}

export function usePaper() {
  const raw = useSyncExternalStore(subscribe, snapshot, () => undefined);
  const { book, issue } = useMemo(() => {
    if (raw === undefined) return { book: null, issue: null };
    if (raw === BLOCKED) return { book: null, issue: "Allow storage in this browser to use practice credits." };
    try {
      return { book: readBook(raw), issue: null };
    } catch {
      return { book: null, issue: "The saved history is unreadable. Reset your portfolio to start again." };
    }
  }, [raw]);

  async function update(change: (current: string | null) => string | null) {
    function persist() {
      if (raw === undefined || raw === BLOCKED) throw new Error("Browser storage is unavailable.");
      if (snapshot() !== raw) {
        window.dispatchEvent(new Event(KEY));
        throw new Error("Your portfolio changed in another tab. Check the new balance and try again.");
      }
      const next = change(raw);
      try {
        if (next === null) localStorage.removeItem(KEY);
        else localStorage.setItem(KEY, next);
      } catch {
        throw new Error("Could not save this change. Check browser storage and try again.");
      }
      window.dispatchEvent(new Event(KEY));
    }
    if (navigator.locks) await navigator.locks.request(KEY, persist);
    else persist();
  }

  return { book, issue, update, canReset: raw !== BLOCKED && typeof raw === "string" };
}

const formatter = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function credits(cents: number | null | undefined, signed = false) {
  if (cents == null) return "—";
  return (signed && cents > 0 ? "+" : "") + formatter.format(cents / 100);
}

export function viewDate(asOf: string) {
  return new Date(asOf).toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
  });
}
