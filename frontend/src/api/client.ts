const configuredBase =
  import.meta.env.VITE_API_BASE_URL?.trim() ||
  import.meta.env.VITE_API_URL?.trim();

export const BASE = (
  configuredBase && configuredBase.length > 0 ? configuredBase : '/api'
).replace(/\/+$/, '');

export async function apiFetch<T>(
  input: RequestInfo,
  init?: RequestInit
): Promise<T> {
  const res = await fetch(input, init);
  if (!res.ok) {
    let message = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const body = (await res.json()) as Record<string, unknown>;
      if (typeof body?.detail === 'string') message = body.detail;
      else if (typeof body?.message === 'string') message = body.message;
    } catch {
      // ignore JSON parse error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}
