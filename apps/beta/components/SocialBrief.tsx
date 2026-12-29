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
      {c.coverage.dailymotion.status==="fresh" && <p>Dailymotion · {integer(c.coverage.dailymotion.count)} matching titles from {c.coverage.dailymotion.examined} search results in the 90-day sample.</p>}
      <p>Mastodon · {c.mastodon.status === "fresh" ? integer(uses(c)) + " tag uses in 6 days" : c.mastodon.status}.
        {" "}Bluesky · {c.bluesky.status === "fresh" ? integer(c.bluesky.authors) + " authors in " +
          (c.bluesky.coverageSeconds < 60 ? c.bluesky.coverageSeconds + "s" : Math.floor(c.bluesky.coverageSeconds / 60) + " min") : c.bluesky.status}.
        {" "}Social activity doesn’t set this market’s price.</p>
      {c.twitchLogin && <Link href={"/streams?channel="+c.twitchLogin}>Explore Twitch audience <ArrowUpRight size={16}/></Link>}
    </> : <p>{failed ? "Social feeds unavailable." : "Checking social activity…"}</p>}
  </div>;
}
