"use client";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { useSocial, uses, signalTitle } from "@/lib/social";
import { integer } from "@/lib/attention";

export function SocialBrief({symbol}: {symbol: string}) {
  const {data, failed} = useSocial();
  const c = data?.creators.find(item => item.symbol === symbol);
  return <div className="social-brief">
    <Link href={"/social?creator=" + symbol}>Social feeds <ArrowUpRight size={16}/></Link>
    {c ? <>
      <span>{signalTitle(c.signal)}</span>
      <p>Mastodon · {c.mastodon.status === "fresh" ? integer(uses(c)) + " tag uses in 6 days" : c.mastodon.status}.
        {" "}Bluesky · {c.bluesky.status === "fresh" ? integer(c.bluesky.authors) + " authors in " +
          (c.bluesky.coverageSeconds < 60 ? c.bluesky.coverageSeconds + "s" : Math.floor(c.bluesky.coverageSeconds / 60) + " min") : c.bluesky.status}.
        {" "}Social activity doesn’t set this market’s price.</p>
    </> : <p>{failed ? "Social feeds unavailable." : "Checking social activity…"}</p>}
  </div>;
}
