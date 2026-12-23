import Link from "next/link";

export default function NotFound() {
  return <main className="beta-container empty"><h1>Page not found</h1>
    <Link className="action" href="/markets">Explore markets</Link></main>;
}
