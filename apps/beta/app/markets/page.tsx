import { Board } from "@/components/Markets";
export const metadata = {title:"Article practice"};
export default function Markets() {
  return <main className="beta-container listing"><p className="hint">Separate simulator · Wikipedia pageviews only. <a href="/creator-index" className="accent">Open the social index ↗</a> · <a className="accent" href="/portfolio">Portfolio</a></p><Board/></main>;
}
