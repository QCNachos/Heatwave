"use client";

import Link from "next/link";
import { ArrowDownRight, ArrowRight, ArrowUpRight, Check, Wallet } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import type { AttentionMarket } from "../lib/attention";
import { fee, maxStake, parseStake, placeOrder, quote, type Side } from "../lib/paper";
import { credits, usePaper, viewDate } from "../lib/paperStorage";
import s from "./paper.module.css";

export default function PaperTicket({ market }: { market: AttentionMarket }) {
  return <Ticket key={market.symbol} market={market} />;
}

function Ticket({ market }: { market: AttentionMarket }) {
  const { book, issue, update } = usePaper();
  const [side, setSide] = useState<Side>("long");
  const [amount, setAmount] = useState("250");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const id = useId();
  const stake = parseStake(amount);
  const mark = quote(market);
  const cost = stake ? stake + fee(stake) : null;
  const available = book ? maxStake(book.cash) : 0;
  const blocked = issue || (!mark ? "A daily view count is required to trade."
    : mark.stale ? "New trades are paused until fresh data arrives."
    : !stake ? "Enter 1 to 10,000 credits, with up to two decimals."
    : book && stake > available ? "Your balance must cover the stake and entry fee." : null);

  const warning = error || ((!confirmation || !mark || mark.stale) && blocked);

  function clear() {
    setError("");
    setConfirmation("");
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || blocked || !book || !stake || !mark) return;
    setBusy(true);
    clear();
    try {
      await update((raw) => placeOrder(raw, market, side, stake));
      setConfirmation(`Opened ${side} on ${market.symbol} at ${mark.views.toLocaleString("en-US")} views.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open this trade.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className={s.ticket} onSubmit={submit} aria-label="Practice trade">
      <div className={s.line}>
        <h2>Practice trade</h2>
        <Link className={s.link} href="/portfolio"><Wallet size={15} /> Portfolio</Link>
      </div>
      <div className={s.sides} role="group" aria-label="Direction">
        <button type="button" aria-pressed={side === "long"} className={s.up}
          onClick={() => { clear(); setSide("long"); }}><ArrowUpRight size={18} />Long</button>
        <button type="button" aria-pressed={side === "short"} className={s.down}
          onClick={() => { clear(); setSide("short"); }}><ArrowDownRight size={18} />Short</button>
      </div>
      <p className={s.direction}>You gain if daily views {side === "long" ? "rise" : "fall"} enough to cover fees.</p>
      <div className={s.line}>
        <label htmlFor={id}>Stake</label>
        <span className={s.balance}>Available <b>{credits(book?.cash)}</b></span>
      </div>
      <div className={s.field}>
        <input id={id} inputMode="decimal" autoComplete="off" value={amount} maxLength={8}
          aria-label="Stake in practice credits" aria-describedby={id + "-summary"}
          onChange={(event) => { clear(); setAmount(event.target.value); }} />
        <span>credits</span>
        <button type="button" disabled={available < 100} onClick={() => {
          clear(); setAmount((available / 100).toFixed(2));
        }}>Max</button>
      </div>
      <dl className={s.details} id={id + "-summary"}>
        <div><dt>Entry views</dt><dd>{mark?.views.toLocaleString("en-US") ?? "—"}</dd></div>
        {mark && <div><dt>View date · UTC</dt><dd>{viewDate(mark.asOf)}</dd></div>}
        <div><dt>Entry fee · 0.025%</dt><dd>{credits(stake ? fee(stake) : null)}</dd></div>
        <div><dt>Total cost</dt><dd>{credits(cost)} credits</dd></div>
      </dl>
      <button type="submit" className={s.primary} disabled={!book || !!blocked || busy}>
        {busy ? "Saving…" : `Open ${side} on ${market.symbol}`}<ArrowRight size={17} />
      </button>
      {confirmation && <div className={s.success} role="status">
        <Check size={16} /><span>{confirmation} <Link href="/portfolio">View position →</Link></span>
      </div>}
      {warning && <p role="alert" className={s.warning}>{warning}</p>}
      <p className={s.note}>Practice credits only. Saved in this browser.</p>
      <details className={s.rules}>
        <summary>How returns work</summary>
        <p>At 1×, a 10% rise in daily Wikipedia views earns a long 10% of its stake before fees. A short loses 10%. Each side pays 0.025% of the original stake to enter and again to close, rounded to the nearest 0.01 credit with a 0.01 minimum.</p>
        <p>You choose when to close in your portfolio. Your total loss cannot exceed the stake plus the entry fee.</p>
      </details>
    </form>
  );
}
