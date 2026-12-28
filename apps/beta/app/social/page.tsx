import { Suspense } from "react";
import Dashboard from "./Dashboard";
import "./social.css";

export const metadata = {title: "Social feeds"};

export default function Social() {
  return <main className="beta-container social">
    <Suspense fallback={<p role="status">Loading social feeds…</p>}><Dashboard/></Suspense>
  </main>;
}
