"use client";

type Row = {
  priceUsd: number;
  sizeContracts: number;
  side: string;
  time: string;
  synthetic?: boolean;
};

export function RecentTrades({ trades }: { trades: Row[] }) {
  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <h3 className="text-sm font-semibold text-foreground">Recent trades</h3>
      <div className="mt-2 max-h-56 overflow-auto text-xs">
        <table className="w-full text-left">
          <thead className="sticky top-0 bg-card text-muted">
            <tr>
              <th className="py-1">Price</th>
              <th className="py-1">Size</th>
              <th className="py-1">Time</th>
            </tr>
          </thead>
          <tbody>
            {[...trades].reverse().map((t, i) => {
              const up = t.side === "long";
              return (
                <tr key={`${t.time}-${i}`} className="border-t border-border">
                  <td className={`py-1 tabular-nums ${up ? "text-green-600" : "text-red-600"}`}>
                    ${t.priceUsd.toFixed(2)}
                  </td>
                  <td className="py-1 tabular-nums text-foreground">{t.sizeContracts.toFixed(2)}</td>
                  <td className="py-1 text-muted">{new Date(t.time).toLocaleTimeString()}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
