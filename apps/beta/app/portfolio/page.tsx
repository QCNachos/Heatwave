"use client";

import { ArrowRight, ArrowUpRight, ChartNoAxesCombined, RefreshCw, RotateCcw, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useAttention, type AttentionMarket } from "../../lib/attention";
import { STARTING_CASH, closeOrder, quote, returns, type PaperBook, type Position } from "../../lib/paper";
import { credits, usePaper, viewDate } from "../../lib/paperStorage";
import s from "../../components/paper.module.css";

type Action = { kind: "reset"; book: PaperBook | null } | {
  kind: "close";
  book: PaperBook;
  position: Position;
  market: AttentionMarket;
  stale: boolean;
};

function color(amount: number | null) {
  return !amount ? "" : amount > 0 ? s.up : s.down;
}

function Creator({ position, name }: { position: Position; name?: string }) {
  return (
    <div className={s.creator}>
      <Link href={`/markets/${position.symbol}`}>{name ?? position.symbol}<ArrowUpRight size={14} /></Link>
      <span className={position.side === "long" ? s.up : s.down}>{position.side}</span>
      <small> · {position.symbol}</small>
    </div>
  );
}

function Views({ views, date, stale = false }: { views: number; date: string; stale?: boolean }) {
  return (
    <div>
      {views.toLocaleString("en-US")}
      <small className={stale ? s.delayed : ""}>{stale && "Stale · "}{viewDate(date)}</small>
    </div>
  );
}

function Confirm({ action, onConfirm, onCancel }: {
  action: Action;
  onConfirm: () => Promise<void>;
  onCancel: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const node = dialog.current!;
    node.showModal();
    return () => node.close();
  }, []);
  const close = action.kind === "close";
  const result = close ? returns(action.position, action.market.views!) : null;
  return (
    <dialog ref={dialog} className={s.dialog} aria-labelledby="confirm-title" onCancel={onCancel}>
      <div className={s.line}>
        <h2 id="confirm-title">{close ? `Close ${action.position.symbol} ${action.position.side}?` : "Reset portfolio?"}</h2>
        <button onClick={onCancel} aria-label="Dismiss" className={s.dismiss}><X size={19} /></button>
      </div>
      {close && result ? (
        <>
          {action.stale && <p className={s.warning}>This count is stale. You can wait for a new count or close at the value below.</p>}
          <dl className={s.details}>
            <div><dt>Exit views</dt><dd>{action.market.views!.toLocaleString("en-US")}</dd></div>
            <div><dt>View date · UTC</dt><dd>{viewDate(action.market.asOf!)}</dd></div>
            <div><dt>Net P&amp;L</dt><dd className={color(result.net)}>{credits(result.net, true)}</dd></div>
            <div><dt>Returned to balance</dt><dd>{credits(result.payout)}</dd></div>
          </dl>
        </>
      ) : <p>All practice trades and history in this browser will be erased. You’ll start again with 10,000 credits.</p>}
      {error && <p className={s.warning} role="alert">{error}</p>}
      <div className={s.actions}>
        <button className={s.secondary} onClick={onCancel}>Cancel</button>
        <button className={s.primary} disabled={busy || !!error} onClick={async () => {
          setBusy(true);
          try {
            await onConfirm();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Could not save this change.");
          } finally {
            setBusy(false);
          }
        }}>{close ? (action.stale ? "Close at stale count" : "Confirm close") : "Erase and reset"}</button>
      </div>
    </dialog>
  );
}

export default function PortfolioPage() {
  const { markets, loading, error, retry } = useAttention();
  const { book, issue, update, canReset } = usePaper();
  const [action, setAction] = useState<Action | null>(null);
  const [notice, setNotice] = useState("");
  const [historyLimit, setHistoryLimit] = useState(10);
  const index = new Map(markets.map((market) => [market.symbol, market]));
  const positions = (book?.open ?? []).map((position) => {
    const market = index.get(position.symbol);
    const mark = quote(market, position);
    return { position, market, mark, pnl: mark ? returns(position, mark.views).net : null };
  });
  const complete = positions.every((row) => row.mark);
  const delayed = positions.some((row) => row.mark?.stale);
  const unrealized = complete && book ? positions.reduce((sum, row) => sum + row.pnl!, 0) : null;
  const equity = unrealized == null || !book ? null : STARTING_CASH + book.realized + unrealized;

  async function confirm() {
    if (!action || action.book !== book) throw new Error("Your portfolio changed. Review it again.");
    if (action.kind === "reset") {
      await update(() => null);
      setNotice("Portfolio reset to 10,000 credits.");
      setHistoryLimit(10);
    } else {
      const { market, position, stale } = action;
      const latest = index.get(market.symbol);
      if (!latest || latest.views !== market.views || latest.asOf !== market.asOf || latest.status !== market.status)
        throw new Error("The view count or status changed. Review this position again.");
      await update((raw) => closeOrder(raw, latest, position.id, stale));
      setNotice(`Closed ${market.symbol} ${position.side} for ${credits(returns(position, market.views!).net, true)} credits after fees.`);
    }
    setAction(null);
  }

  return (
    <main className={`beta-container ${s.portfolio}`}>
      <header className={s.heading}>
        <div>
          <p className={s.eyebrow}>Practice account</p>
          <h1>Portfolio</h1>
          <p>Start with 10,000 practice credits. Trades stay in this browser.</p>
        </div>
        <Link className={s.primary} href="/markets">Explore markets <ArrowRight size={17} /></Link>
      </header>

      {issue && <p className={s.warning} role="alert">{issue}</p>}
      {notice && <div className={s.notice} role="status">{notice}<button className={s.dismiss} onClick={() => setNotice("")} aria-label="Dismiss"><X size={17} /></button></div>}
      <dl className={s.metrics}>
        <div><dt>Equity · credits</dt><dd>{credits(equity)}</dd></div>
        <div><dt>Available</dt><dd>{credits(book?.cash)}</dd></div>
        <div><dt>Open P&amp;L</dt><dd className={color(unrealized)}>{credits(unrealized, true)}</dd></div>
        <div><dt>Realized P&amp;L</dt><dd className={color(book?.realized ?? null)}>{credits(book?.realized, true)}</dd></div>
      </dl>

      {positions.length > 0 && (error || delayed || !complete) && (
        <div className={s.alert} role="status">
          {loading ? "Checking daily view counts…" : error || (!complete
            ? "Some counts are unavailable. Total estimates and affected exits are paused."
            : "Estimates include stale counts. You can review each count before closing.")}
          <button type="button" className={s.link} disabled={loading} onClick={retry}><RefreshCw size={14} /> Refresh</button>
        </div>
      )}

      {book && <>
        <section className={s.panel}>
          <h2>Open positions <span>{positions.length}</span></h2>
          {positions.length === 0 ? (
            <div className={s.empty}>
              <ChartNoAxesCombined size={28} />
              <h3>No open positions</h3>
              <p>Pick a creator and trade on whether their daily Wikipedia views will rise or fall.</p>
              <Link href="/markets" className={s.link}>Find a creator <ArrowRight size={16} /></Link>
            </div>
          ) : <>
            <div className={s.labels}>
              <span>Creator</span><span>Stake</span><span>Entry views</span><span>Latest views</span><span>Net P&amp;L</span>
            </div>
            {positions.map(({ position, market, mark, pnl }) => (
              <div className={s.trade} key={position.id}>
                <Creator position={position} name={market?.name} />
                <div data-label="Stake">{credits(position.stake)}</div>
                <div data-label="Entry views"><Views views={position.views} date={position.asOf} /></div>
                <div data-label="Latest views">{mark ? <Views views={mark.views} date={mark.asOf} stale={mark.stale} /> : "Unavailable"}</div>
                <div data-label="Net P&L" className={color(pnl)}>{credits(pnl, true)}</div>
                <button className={s.secondary} disabled={!market || !mark} onClick={() => {
                  if (market && mark) setAction({ kind: "close", position, book, market, stale: mark.stale });
                }}>Close</button>
              </div>
            ))}
          </>}
        </section>

        <section className={s.panel}>
          <h2>Closed trades <span>{book.closed.length}</span></h2>
          {book.closed.length === 0 ? <p className={s.noHistory}>Closed trades will appear here.</p> : <>
            <div className={s.labels}>
              <span>Creator</span><span>Stake</span><span>Entry views</span><span>Exit views</span><span>Net P&amp;L</span>
            </div>
            {book.closed.slice(0, historyLimit).map((position) => (
              <div className={s.trade} key={position.id}>
                <Creator position={position} name={index.get(position.symbol)?.name} />
                <div data-label="Stake">{credits(position.stake)}</div>
                <div data-label="Entry views"><Views views={position.views} date={position.asOf} /></div>
                <div data-label="Exit views"><Views views={position.exit.views} date={position.exit.asOf} /></div>
                <div data-label="Net P&L" className={color(position.net)}>{credits(position.net, true)}</div>
              </div>
            ))}
            {historyLimit < book.closed.length &&
              <button className={s.more} onClick={() => setHistoryLimit(historyLimit + 10)}>Show more</button>}
          </>}
        </section>
      </>}

      <div className={s.bottom}>
        <p>View dates are in UTC. Equity and net P&amp;L include entry and exit fees of 0.025% of the stake each, with a 0.01 credit minimum. Losses are capped at the stake plus the entry fee.</p>
        {canReset && <button className={s.reset} onClick={() => setAction({ kind: "reset", book })}><RotateCcw size={14} /> Reset portfolio</button>}
      </div>
      {action && <Confirm action={action} onConfirm={confirm} onCancel={() => setAction(null)} />}
    </main>
  );
}
