// Practice credits only. Persist fills and reconstruct all balances in hundredths of a credit.
export const STARTING_CASH = 1_000_000;
const MAX_ORDERS = 2_000;
const DAY_MS = 86_400_000;

export type Side = "long" | "short";
type Print = { views: number; asOf: string };
type Feed = {
  symbol: string;
  views: number | null;
  asOf: string | null;
  status: "fresh" | "stale" | "unavailable";
  updatedAt?: string | null;
};
type Open = Print & { type: "open"; at: number; symbol: string; side: Side; stake: number };
type Close = Print & { type: "close"; at: number; id: number };
type Fill = Open | Close;
export type Position = Open & { id: number };
export type Closed = Position & { exit: Close; net: number };
export type PaperBook = {
  cash: number;
  realized: number;
  open: Position[];
  closed: Closed[];
  fills: Fill[];
};

export function parseStake(text: string): number | null {
  const match = /^(\d{1,5})(?:[.,](\d{0,2}))?$/.exec(text.trim());
  if (!match) return null;
  const stake = Number(match[1]) * 100 + Number((match[2] ?? "").padEnd(2, "0"));
  return stake >= 100 && stake <= STARTING_CASH ? stake : null;
}

export function fee(stake: number) {
  return Math.max(1, Math.round(stake / 4_000));
}

export function maxStake(cash: number) {
  const estimate = Math.floor(Math.min(STARTING_CASH + fee(STARTING_CASH), cash) * 4_000 / 4_001);
  if (estimate + fee(estimate) > cash) return Math.max(0, estimate - 1);
  return estimate + Number(estimate + 1 + fee(estimate + 1) <= cash && estimate < STARTING_CASH);
}

// 1× return on the change in views. No debt, even when views more than double for a short.
export function returns(position: Position, mark: number) {
  const move = (mark - position.views) * (position.side === "long" ? 1 : -1);
  const gross = Math.sign(move) * Math.round(position.stake * Math.abs(move) / position.views);
  const payout = Math.max(0, position.stake + gross - fee(position.stake));
  return { payout, net: payout - position.stake - fee(position.stake) };
}

function age(asOf: string | null, at: number) {
  if (!asOf || !/^\d{4}-\d{2}-\d{2}$/.test(asOf)) return NaN;
  const day = Date.parse(asOf);
  if (!Number.isFinite(day) || new Date(day).toISOString().slice(0, 10) !== asOf) return NaN;
  return Math.floor((at - day) / DAY_MS);
}

function validViews(views: number | null): views is number {
  return views !== null && Number.isSafeInteger(views) && views > 0 && views <= 1_000_000_000;
}

// Re-check UTC age at execution even if this tab has been open for days.
export function quote(market?: Feed, position?: Position, at = Date.now()) {
  if (
    !market || !market.asOf || !validViews(market.views) ||
    (market.status !== "fresh" && market.status !== "stale") ||
    (position && (market.symbol !== position.symbol || market.asOf < position.asOf))
  ) return null;
  const days = age(market.asOf, at);
  if (!(days >= 1)) return null;
  // The API also pauses entries if the background worker has been idle for 12 hours.
  const elapsed = market.updatedAt ? at - Date.parse(market.updatedAt) : 0;
  const stale = market.status === "stale" || days > 2 || !Number.isFinite(elapsed) || elapsed > DAY_MS / 2;
  return { views: market.views, asOf: market.asOf, stale };
}

function invalid(): never {
  throw new Error("The saved practice history is invalid. Reset the portfolio to start again.");
}

export function readBook(raw: string | null): PaperBook {
  if (raw !== null && raw.length > 1_000_000) invalid();
  let fills: Fill[];
  try {
    fills = raw === null ? [] : JSON.parse(raw);
  } catch {
    invalid();
  }
  if (!Array.isArray(fills) || fills.length > MAX_ORDERS * 2) invalid();
  let cash = STARTING_CASH;
  let realized = 0;
  const open = new Map<number, Position>();
  const closed: Closed[] = [];
  for (const [i, fill] of fills.entries()) {
    if (!fill || !Number.isSafeInteger(fill.at) || !validViews(fill.views) ||
        typeof fill.asOf !== "string" || !(age(fill.asOf, fill.at) >= 1)) invalid();
    if (fill.type === "open") {
      if (typeof fill.symbol !== "string" || !/^[A-Z0-9]{1,20}$/.test(fill.symbol) ||
          (fill.side !== "long" && fill.side !== "short") ||
          !Number.isSafeInteger(fill.stake) || fill.stake < 100 || fill.stake > STARTING_CASH ||
          age(fill.asOf, fill.at) > 2 || open.size + closed.length >= MAX_ORDERS) invalid();
      cash -= fill.stake + fee(fill.stake);
      if (cash < 0) invalid();
      open.set(i + 1, { ...fill, id: i + 1 });
    } else if (fill.type === "close") {
      const position = open.get(fill.id);
      if (!position || fill.asOf < position.asOf || fill.at < position.at) invalid();
      const { payout, net } = returns(position, fill.views);
      cash += payout;
      realized += net;
      if (!Number.isSafeInteger(cash) || !Number.isSafeInteger(realized)) invalid();
      closed.push({ ...position, exit: fill, net });
      open.delete(position.id);
    } else {
      invalid();
    }
  }
  return { cash, realized, open: Array.from(open.values()).reverse(), closed: closed.reverse(), fills };
}

function append(book: PaperBook, fill: Fill) {
  const next = JSON.stringify([...book.fills, fill]);
  readBook(next); // Never persist a fill we cannot reconstruct.
  return next;
}

export function placeOrder(raw: string | null, market: Feed, side: Side, stake: number, at = Date.now()) {
  const book = readBook(raw);
  const mark = quote(market, undefined, at);
  if (!mark || mark.stale) throw new Error("A fresh daily view count is required.");
  if (!Number.isSafeInteger(stake) || stake < 100 || stake > STARTING_CASH)
    throw new Error("Stake must be between 1 and 10,000 credits.");
  if (stake + fee(stake) > book.cash) throw new Error("Insufficient credits for stake and fee.");
  if (book.open.length + book.closed.length >= MAX_ORDERS)
    throw new Error("Practice history is full. Reset your portfolio to start again.");
  return append(book, {
    type: "open", symbol: market.symbol, side, stake, at, asOf: mark.asOf, views: mark.views,
  });
}

export function closeOrder(raw: string | null, market: Feed, id: number, allowStale: boolean, at = Date.now()) {
  const book = readBook(raw);
  const position = book.open.find((p) => p.id === id);
  if (!position) throw new Error("This position is no longer open.");
  const mark = quote(market, position, at);
  if (!mark || (mark.stale && !allowStale)) throw new Error("Check the latest available view count before closing.");
  return append(book, { type: "close", id, at, asOf: mark.asOf, views: mark.views });
}
