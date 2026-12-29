"use client";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { useSocial } from "@/lib/social";
import { integer } from "@/lib/attention";

export function SocialBrief({symbol}: {symbol: string}) {
  const {data, failed} = useSocial();
  const c = data?.creators.find(item => item.symbol === symbol);
  return <div className="social-brief">
    <Link href={"/social?creator=" + symbol}>Social feeds <ArrowUpRight size={16}/></Link>
    {c ? <>
      <span>TikTok · YouTube · Instagram · Facebook</span>
      {c.youtube.status==="fresh" && c.youtube.videos[0]?.views!=null && <p>YouTube · {integer(c.youtube.videos[0].views)} views on the latest sampled upload.</p>}
      <p>Explore the TikTok profile or compare saved account metrics. Social activity doesn’t set this market’s price.</p>
      {c.twitchLogin && <Link href={"/streams?channel="+c.twitchLogin}>Explore Twitch audience <ArrowUpRight size={16}/></Link>}
    </> : <p>{failed ? "Social feeds unavailable." : "Checking social activity…"}</p>}
  </div>;
}
