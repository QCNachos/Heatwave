const base = () => process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type FetchOpts = { headers?: Record<string, string> };

export async function apiGet<T>(path: string, opts?: FetchOpts): Promise<T> {
  const res = await fetch(`${base()}${path}`, {
    cache: "no-store",
    headers: opts?.headers,
  });
  if (!res.ok) throw new Error(`${path} ${res.status}`);
  return res.json() as Promise<T>;
}

export async function apiPost<T>(path: string, body?: unknown, opts?: FetchOpts): Promise<T> {
  const res = await fetch(`${base()}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(opts?.headers ?? {}) },
    body: body ? JSON.stringify(body) : "{}",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { error?: string }).error || `${path} ${res.status}`);
  }
  return res.json() as Promise<T>;
}

/** POST with Privy bearer token when configured. */
export async function apiPostAuth<T>(path: string, body?: unknown): Promise<T> {
  const { authHeaders } = await import("@/lib/apiAuth");
  return apiPost<T>(path, body, { headers: await authHeaders() });
}
