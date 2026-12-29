"use client";

export default function PageError({reset}: {reset: () => void}) {
  return <main className="beta-container empty"><h1>This page couldn’t load.</h1>
    <button className="action" onClick={reset}>Try again</button></main>;
}
