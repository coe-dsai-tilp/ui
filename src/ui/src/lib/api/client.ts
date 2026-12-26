// A small client for the Core API (the api repo, branch final-api; docs/api.md).
//
// Live mode is on when VITE_API_URL is set, for example by `npm run dev:api`,
// which reads .env.api. Without it every page keeps using the stub store, so
// the build, the smoke test and the browser suites stay as they were.

export const API = String(import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '');
export const live = API !== '';
// Dev sign-in (unsigned dev:<name> tokens) only when the env file asks for it.
// The API also refuses those tokens unless it runs with APP_ENV=development.
// A built copy has it only with VITE_DEV_AUTH_BUILD=1 too, for a demo deployment
// that sits behind a password page; anyone who reaches it can sign in as anyone.
export const devAuthInBuild = !import.meta.env.DEV && import.meta.env.VITE_DEV_AUTH_BUILD === '1';
export const devAuth = live && (import.meta.env.DEV || devAuthInBuild) && import.meta.env.VITE_DEV_AUTH === '1';

const TOKEN = 'api-token';
const TIMEOUT_MS = 15000;

// An auth generation changes even when the same account signs in again.
let generation = 0;
let memoryToken: string | null | undefined;
const pendingPosts = new Map<string, { key: string; at: number }>();
let onUnauthorized: (error: ApiError) => void = () => setToken(null);
export function whenUnauthorized(fn: (error: ApiError) => void) {
  onUnauthorized = fn;
}

export function token(): string | null {
  if (memoryToken !== undefined) return memoryToken;
  try {
    const stored = sessionStorage.getItem(TOKEN);
    return !devAuth && stored?.startsWith('dev:') ? null : stored;
  } catch {
    return null;
  }
}

export function setToken(t: string | null) {
  generation++;
  memoryToken = t;
  pendingPosts.clear();
  try {
    if (t) sessionStorage.setItem(TOKEN, t);
    else sessionStorage.removeItem(TOKEN);
    memoryToken = undefined;
  } catch {
    // The in-memory session still works; reload requires sign-in.
  }
}

export function authSnapshot() {
  return { generation, token: token() };
}
export function currentAuth(snapshot: ReturnType<typeof authSnapshot>) {
  return generation === snapshot.generation && token() === snapshot.token;
}

// A page read may be replaced by a newer route/filter/account read.
export function latestRead() {
  let sequence = 0;
  return {
    start() {
      const n = ++sequence;
      const auth = authSnapshot();
      return () => n === sequence && currentAuth(auth);
    },
    invalidate() { sequence++; }
  };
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
  const auth = authSnapshot();
  const t = auth.token;
  if (t) headers.Authorization = `Bearer ${t}`;
  if (opts.body !== undefined) headers['Content-Type'] = opts.mergePatch ? 'application/merge-patch+json' : 'application/json';
  const body = opts.body === undefined ? undefined : JSON.stringify(opts.body);
  // Reuse the same key for a consecutive, identical, unresolved POST in this session.
  // Only endpoints that honour Idempotency-Key have server-side replay.
  const fingerprint = method === 'POST' ? JSON.stringify([path, body ?? null, opts.ifMatch ?? null]) : null;
  // A different write is a new intent, not a retry of the previous one.
  // GETs between attempts do not discard an unresolved key.
  if (method !== 'GET') {
    for (const key of pendingPosts.keys()) if (key !== fingerprint) pendingPosts.delete(key);
  }
  const now = Date.now();
  for (const [key, value] of pendingPosts) if (now - value.at >= 23 * 60 * 60 * 1000) pendingPosts.delete(key);
  if (fingerprint !== null) {
    const previous = pendingPosts.get(fingerprint);
    const entry = previous ?? { key: crypto.randomUUID(), at: now };
    pendingPosts.set(fingerprint, entry);
    headers['Idempotency-Key'] = entry.key;
  }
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
      cache: t ? 'no-store' : 'default',
      body,
      signal: timer.signal
    });
    text = await res.text();
  } catch (e) {
    if (!currentAuth(auth)) throw new ApiError(0, { title: 'Request superseded', detail: 'The account changed while the request was running.' });
    if (timer.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) {
      throw new ApiError(0, { title: 'API timed out', detail: `No answer from ${API} within ${TIMEOUT_MS / 1000} seconds.` });
    }
    throw new ApiError(0, { title: 'API not reachable', detail: `Could not connect to ${API}. Is the API running?` });
  } finally {
    clearTimeout(stop);
  }
  // Never apply a result (even a 401) to a different login generation.
  if (!currentAuth(auth)) throw new ApiError(0, { title: 'Request superseded', detail: 'The account changed while the request was running.' });
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { title: text.slice(0, 200) };
    }
  }
  const problem = !res.ok ? new ApiError(res.status, (data as Record<string, unknown>) ?? {}) : null;
  // A transport failure leaves the entry pending. A definitive response
  // ends this attempt, except when the API explicitly asks for the same key.
  if (fingerprint !== null && pendingPosts.get(fingerprint)?.key === headers['Idempotency-Key']
      && problem?.type !== 'idempotency-in-progress') pendingPosts.delete(fingerprint);
  if (problem) {
    if (res.status === 401 && t) onUnauthorized(problem);
    throw problem;
  }
  return { data: data as T, etag: res.headers.get('ETag'), status: res.status };
}

export const get = async <T>(path: string) => (await request<T>('GET', path)).data;
export const post = async <T>(path: string, body?: unknown) => (await request<T>('POST', path, { body })).data;
export const put = async <T>(path: string, body?: unknown) => (await request<T>('PUT', path, { body })).data;

// Follows next_cursor to the end. The demo data is small; the cap stops a loop.
export async function all<T>(path: string, cap = 20): Promise<T[]> {
  const out: T[] = [];
  let cursor: string | null = null;
  const seen = new Set<string>();
  const auth = authSnapshot();
  for (let i = 0; i < cap; i++) {
    const sep = path.includes('?') ? '&' : '?';
    const page: { items: T[]; next_cursor: string | null; truncated?: boolean } = await get(cursor ? `${path}${sep}cursor=${encodeURIComponent(cursor)}` : path);
    if (!currentAuth(auth)) throw new ApiError(0, { title: 'Request superseded' });
    out.push(...page.items);
    cursor = page.next_cursor;
    if (!cursor) {
      if (page.truncated) throw new ApiError(0, { title: 'Incomplete results', detail: 'The API marked this list as truncated.' });
      return out;
    }
    if (seen.has(cursor)) throw new ApiError(0, { title: 'Incomplete results', detail: 'The API repeated a pagination cursor.' });
    seen.add(cursor);
  }
  throw new ApiError(0, { title: 'Incomplete results', detail: 'The page limit was reached; the full list could not be loaded.' });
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
