// A small client for the Core API (the api repo, branch final-api; docs/api.md).
//
// Live mode is on when VITE_API_URL is set, for example by `npm run dev:api`,
// which reads .env.api. Without it every page keeps using the stub store, so
// the build, the smoke test and the browser suites stay as they were.

export const API = String(import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '');
export const live = API !== '';
// Dev sign-in (unsigned dev:<name> tokens) only when the env file asks for it.
// The API also refuses those tokens unless it runs with APP_ENV=development.
export const devAuth = live && import.meta.env.VITE_DEV_AUTH === '1';

const TOKEN = 'api-token';
const TIMEOUT_MS = 15000;

// The session registers what to do when the API rejects the token (session.svelte.ts).
let onUnauthorized: () => void = () => setToken(null);
export function whenUnauthorized(fn: () => void) {
  onUnauthorized = fn;
}
function unauthorized() {
  onUnauthorized();
}

export function token(): string | null {
  try {
    return sessionStorage.getItem(TOKEN);
  } catch {
    return null;
  }
}

export function setToken(t: string | null) {
  try {
    if (t) sessionStorage.setItem(TOKEN, t);
    else sessionStorage.removeItem(TOKEN);
  } catch {
    // Storage can be unavailable; the user then signs in again after a reload.
  }
}

// An RFC 9457 problem from the API. Code branches on `type`, never on `title`.
export class ApiError extends Error {
  status: number;
  type: string;
  title: string;
  detail: string;
  problem: Record<string, unknown>;

  constructor(status: number, problem: Record<string, unknown>) {
    const title = String(problem.title ?? 'Request failed');
    const detail = String(problem.detail ?? '');
    super(`${status} ${title}${detail ? `: ${detail}` : ''}`);
    this.status = status;
    this.type = String(problem.type ?? '').split('/').pop() ?? '';
    this.title = title;
    this.detail = detail;
    this.problem = problem;
  }
}

type Options = { body?: unknown; ifMatch?: string; mergePatch?: boolean };
export type Reply<T> = { data: T; etag: string | null; status: number };

export async function request<T>(method: string, path: string, opts: Options = {}): Promise<Reply<T>> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  const t = token();
  if (t) headers.Authorization = `Bearer ${t}`;
  if (opts.body !== undefined) headers['Content-Type'] = opts.mergePatch ? 'application/merge-patch+json' : 'application/json';
  // POSTs honour Idempotency-Key, so a retried click does not act twice.
  if (method === 'POST') headers['Idempotency-Key'] = crypto.randomUUID();
  if (opts.ifMatch) headers['If-Match'] = opts.ifMatch;

  // The whole request, the body included, is given up after TIMEOUT_MS, so a
  // page never stays on "Loading" for ever.
  const timer = new AbortController();
  const stop = setTimeout(() => timer.abort(), TIMEOUT_MS);
  let res: Response;
  let text: string;
  try {
    res = await fetch(`${API}${path}`, {
      method,
      headers,
      body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
      signal: timer.signal
    });
    text = await res.text();
  } catch (e) {
    if (timer.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) {
      throw new ApiError(0, { title: 'API timed out', detail: `No answer from ${API} within ${TIMEOUT_MS / 1000} seconds.` });
    }
    throw new ApiError(0, { title: 'API not reachable', detail: `Could not connect to ${API}. Is the API running?` });
  } finally {
    clearTimeout(stop);
  }
  // A 401 on a request that carried a token: the API no longer accepts it.
  if (res.status === 401 && t) unauthorized();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { title: text.slice(0, 200) };
    }
  }
  if (!res.ok) throw new ApiError(res.status, (data as Record<string, unknown>) ?? {});
  return { data: data as T, etag: res.headers.get('ETag'), status: res.status };
}

export const get = async <T>(path: string) => (await request<T>('GET', path)).data;
export const post = async <T>(path: string, body?: unknown) => (await request<T>('POST', path, { body })).data;
export const put = async <T>(path: string, body?: unknown) => (await request<T>('PUT', path, { body })).data;

// Follows next_cursor to the end. The demo data is small; the cap stops a loop.
export async function all<T>(path: string, cap = 20): Promise<T[]> {
  const out: T[] = [];
  let cursor: string | null = null;
  for (let i = 0; i < cap; i++) {
    const sep = path.includes('?') ? '&' : '?';
    const page: { items: T[]; next_cursor: string | null } = await get(cursor ? `${path}${sep}cursor=${encodeURIComponent(cursor)}` : path);
    out.push(...page.items);
    cursor = page.next_cursor;
    if (!cursor) break;
  }
  return out;
}

export const message = (e: unknown) => (e instanceof Error ? e.message : String(e));

// The field messages of a 422 problem, keyed by the last part of each pointer
// ("/consents/0/action" becomes "consents"), so each sits under its own box.
export function fieldErrors(e: unknown): Record<string, string> {
  const out: Record<string, string> = {};
  if (!(e instanceof ApiError)) return out;
  for (const f of (e.problem.errors as { pointer?: string; message?: string }[] | undefined) ?? []) {
    const key = (f.pointer ?? '').split('/').filter(Boolean)[0] ?? '';
    if (key && !out[key]) out[key] = f.message ?? 'Not valid.';
  }
  return out;
}
