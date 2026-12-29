import type { NextApiRequest, NextApiResponse } from "next";
import { isIP } from "node:net";

export const config = { api: { bodyParser: { sizeLimit: "2kb" } } };

// Only forward the public actions. Never relay cookies, arbitrary URLs or browser-supplied IPs.
export default async function api(req: NextApiRequest, res: NextApiResponse) {
  const endpoint = req.query.endpoint;
  const allowed = ["cohort","coverage","live","streams","attention","social","waitlist"];
  if (typeof endpoint !== "string" || !allowed.includes(endpoint)) return res.status(404).end();
  const join = endpoint === "waitlist";
  const method = join ? "POST" : "GET";
  res.setHeader("Cache-Control", "no-store");
  if (method !== req.method) return res.setHeader("Allow", method).status(405).end();
  if (join && (req.headers["sec-fetch-site"] === "cross-site" ||
    req.headers["content-type"]?.split(";")[0].trim() !== "application/json")) {
    return res.status(400).json({ error: "invalid_json" });
  }
  const forwarded = String(req.headers["x-forwarded-for"] ?? "").split(",").pop()?.trim();
  const peer = process.env.TRUST_EDGE_PROXY === "true" && forwarded && isIP(forwarded)
    ? forwarded : req.socket.remoteAddress ?? "127.0.0.1";
  const origin = process.env.HEATWAVE_API_ORIGIN || "http://127.0.0.1:8000";
  try {
    const upstream = await fetch(new URL("/api/" + endpoint, origin), {
      method, redirect: "error", signal: AbortSignal.timeout(8000),
      headers: { "Content-Type": "application/json", "X-Forwarded-For": peer },
      body: join ? JSON.stringify(req.body) : undefined,
    });
    const result = await upstream.json();
    if (upstream.status === 429) res.setHeader("Retry-After", upstream.headers.get("retry-after") || "60");
    if (!join && endpoint !== "streams" && endpoint !== "cohort" && upstream.ok) res.setHeader("Cache-Control", "public, max-age=30");
    return res.status(upstream.status).json(result);
  } catch {
    return res.status(503).json({ error: "unavailable" });
  }
}
