import {Suspense} from "react";
import StreamsBoard from "./StreamsBoard";
import "./streams.css";

export const metadata = {title:"Live audiences"};
export default function StreamsPage(){
  return <main className="beta-container streams">
    <Suspense fallback={<p role="status">Loading streams…</p>}><StreamsBoard/></Suspense>
  </main>;
}
