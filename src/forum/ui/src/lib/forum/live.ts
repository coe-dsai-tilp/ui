// Live client: the forum service (api repo, branch forums, /forum/api/v1) and,
// for who is signed in and the names of Runs, the Core API.
//
// The service answers in a flatter shape than docs/forum/api.md (author_id and
// author_name instead of author, run_id instead of run, no can, no reply_count).
// thread() and reply() accept both, so the screens follow the design.
import type { Caps, ForumEvent, ListFilter, NewThread, Person, Reply, RunRef, Thread } from './types.ts';
import { isLive } from './types.ts';

export const FORUM = String(import.meta.env.VITE_FORUM_API_URL ?? '').replace(/\/+$/, '');
export const CORE = String(import.meta.env.VITE_CORE_API_URL ?? '').replace(/\/+$/, '');
export const live = !!FORUM;
export const devAuth = import.meta.env.VITE_DEV_AUTH === '1';
const TOKEN = 'forum-token';

export const token = {
  get: () => sessionStorage.getItem(TOKEN) ?? '',
  set: (t: string) => (t ? sessionStorage.setItem(TOKEN, t) : sessionStorage.removeItem(TOKEN))
};

export class ForumError extends Error {
  constructor(public status: number, public type: string, message: string) {
    super(message);
  }
}

// Words for a problem of the service (api.md section 5), by its type.
function words(status: number, type: string, p: Record<string, unknown>): string {
  const errors = (p.errors as { message?: string }[] | undefined) ?? [];
  switch (type) {
    case 'not-found': return 'Not found. The thread does not exist, or you may not see it.';
    case 'thread-closed': return 'This thread is closed to replies.';
    case 'invalid-transition': return 'That change of status is not allowed now.';
    case 'target-not-found': return 'The post you report is not in this Run, or you cannot see it.';
    case 'unauthenticated': return 'Your sign-in is no longer valid. Sign in again.';
    case 'user-suspended': return 'Your account is suspended. You can still file and follow your own grievances.';
    case 'user-erased': return 'This account was erased.';
    case 'precondition-failed': return 'Someone changed this thread meanwhile. It was loaded again: check and try once more.';
    case 'rate-limited': return 'Too many posts. Wait a minute and try again.';
    case 'service-unavailable': return 'The forum cannot reach Core right now, so it shows nothing. Try again soon.';
    case 'validation': return errors[0]?.message ?? String(p.detail ?? 'Check the form.');
    case 'forbidden': return 'You may not do that.';
  }
  return String(p.detail ?? p.title ?? `The forum answered ${status}.`);
}

const etags = new Map<string, string>();

async function call<T>(base: string, path: string, init: RequestInit & { match?: string } = {}): Promise<{ data: T; etag: string | null }> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (init.body) headers['Content-Type'] = 'application/json';
  if (token.get()) headers.Authorization = `Bearer ${token.get()}`;
  if (init.method === 'POST' && /\/(threads|replies|attachments)$/.test(path)) headers['Idempotency-Key'] = crypto.randomUUID();
  if (init.match) headers['If-Match'] = init.match;
  let res: Response;
  try {
    res = await fetch(base + path, { ...init, headers, cache: 'no-store' });
  } catch {
    throw new ForumError(0, 'network', `Could not reach ${base}. Is it running?`);
  }
  const text = await res.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { title: text.slice(0, 200) };
  }
  if (!res.ok) {
    const p = (data ?? {}) as Record<string, unknown>;
    const type = String(p.type ?? '').split('/').pop() ?? '';
    throw new ForumError(res.status, type, words(res.status, type, p));
  }
  return { data: data as T, etag: res.headers.get('ETag') };
}
const forum = <T>(path: string, init?: RequestInit & { match?: string }) => call<T>(FORUM, path, init);
const core = <T>(path: string) => call<T>(CORE, path);

type Raw = Record<string, unknown> & { id: string; ref: string };
const person = (id: unknown, name: unknown): Person => ({ id: String(id ?? ''), display_name: String(name ?? 'Unknown user') });

// Caps of the caller, per Run, for the can flags the service does not send.
let meNow: Person | null = null;
const capCache = new Map<string, Promise<Caps>>();
function capsFor(run?: string): Promise<Caps> {
  const key = run ?? '';
  if (!capCache.has(key)) capCache.set(key, forum<Caps>(`/me/capabilities${run ? `?run=${encodeURIComponent(run)}` : ''}`).then((r) => r.data));
  return capCache.get(key)!;
}

async function thread(raw: Raw): Promise<Thread> {
  const t: Thread = {
    id: raw.id,
    ref: raw.ref,
    type: raw.type as Thread['type'],
    run: (raw.run as RunRef | null) ?? (raw.run_id ? { id: String(raw.run_id) } : null),
    subject: (raw.subject as Thread['subject']) ?? (raw.subject_type ? { type: String(raw.subject_type), ref: String(raw.subject_ref) } : null),
    target: (raw.target as Thread['target']) ?? (raw.target_reply_id ? { kind: 'reply', id: String(raw.target_reply_id) } : raw.target_thread_id ? { kind: 'thread', id: String(raw.target_thread_id) } : null),
    audience: (raw.audience as string | null) ?? null,
    author: (raw.author as Person) ?? person(raw.author_id, raw.author_name),
    participants: (raw.participants as string[]) ?? [],
    title: String(raw.title ?? ''),
    body: String(raw.body ?? ''),
    status: String(raw.status),
    assignee: (raw.assignee as Person | null) ?? (raw.assignee_id ? person(raw.assignee_id, raw.assignee_name ?? 'Assigned') : null),
    ack_due_at: (raw.ack_due_at as string) ?? null,
    due_at: (raw.due_at as string) ?? null,
    acknowledged_at: (raw.acknowledged_at as string) ?? null,
    resolution: (raw.resolution as string) ?? null,
    resolved_at: (raw.resolved_at as string) ?? null,
    closed_at: (raw.closed_at as string) ?? null,
    edited_at: (raw.edited_at as string) ?? null,
    reply_count: (raw.reply_count as number) ?? null,
    last_activity_at: String(raw.last_activity_at ?? raw.created_at),
    created_at: String(raw.created_at),
    can: raw.can as Thread['can']
  };
  if (!t.can) {
    // The service sends no can (api.md asks for it), so it is worked out from
    // GET /me/capabilities. Only for the buttons: the service still decides.
    const caps = await capsFor(t.run?.id);
    const mine = !!meNow && t.author.id === meNow.id;
    const handle = caps.handle.includes(t.type);
    const open = t.type === 'discussion' || t.type === 'staff_note' ? t.status === 'open' : isLive(t);
    t.can = {
      handle,
      reply: open && (handle || mine || (!!meNow && t.participants.includes(meNow.id)) || (t.type === 'discussion' && caps.create.includes('discussion'))),
      edit: mine && t.type === 'discussion' && t.status === 'open',
      withdraw: mine && ['post_report', 'content_report', 'grievance'].includes(t.type) && isLive(t)
    };
  }
  return t;
}

const reply = (raw: Record<string, unknown>): Reply => ({
  id: String(raw.id),
  thread: String(raw.thread ?? raw.thread_id),
  author: (raw.author as Person) ?? person(raw.author_id, raw.author_name),
  body: String(raw.body ?? ''),
  internal: !!raw.internal,
  status: (raw.status as Reply['status']) ?? 'visible',
  edited_at: (raw.edited_at as string) ?? null,
  created_at: String(raw.created_at)
});

async function pages<T>(path: string, cap = 10): Promise<T[]> {
  const out: T[] = [];
  let cursor: string | null = null;
  for (let i = 0; i < cap; i++) {
    const sep = path.includes('?') ? '&' : '?';
    const { data }: { data: { items: T[]; next_cursor: string | null } } = await forum<{ items: T[]; next_cursor: string | null }>(cursor ? `${path}${sep}cursor=${encodeURIComponent(cursor)}` : path);
    out.push(...(data.items ?? []));
    cursor = data.next_cursor;
    if (!cursor) break;
  }
  return out;
}

// The service's list filter takes a Run's UUID, not its short form.
const runIds = new Map<string, RunRef>();
async function runRef(run: string): Promise<RunRef> {
  if (runIds.has(run)) return runIds.get(run)!;
  const { data } = await core<{ id: string; short: string; name: string; course?: { title: string } }>(`/runs/${encodeURIComponent(run)}`);
  const r = { id: data.id, short: data.short, name: data.course ? `${data.course.title}, ${data.name}` : data.name };
  runIds.set(r.id, r);
  runIds.set(r.short, r);
  return r;
}

async function load(ref: string): Promise<Thread> {
  const { data, etag } = await forum<Raw>(`/threads/${encodeURIComponent(ref)}`);
  if (etag) etags.set(data.id, etag);
  return thread(data);
}
async function change(ref: string, path: string, body: unknown): Promise<Thread> {
  const t = await load(ref);
  const { data, etag } = await forum<Raw>(`/threads/${encodeURIComponent(t.id)}${path}`, { method: path ? 'POST' : 'PATCH', body: JSON.stringify(body), match: etags.get(t.id) });
  if (etag) etags.set(data.id, etag);
  return thread(data);
}

export const liveApi = {
  async me(): Promise<Person | null> {
    if (!token.get()) return (meNow = null);
    const { data } = await core<{ id: string; display_name: string | null; email: string }>('/users/me');
    capCache.clear();
    return (meNow = { id: data.id, display_name: data.display_name ?? data.email });
  },
  // Without a Run, the service answers for the platform only. A Run's authors
  // handle its content reports, so their Runs (run.write grants in Core) are
  // asked too, and the answers merged: this decides which queue tabs show.
  async caps(run?: string): Promise<Caps> {
    const base = await capsFor(run);
    if (run || !token.get()) return base;
    let ids: string[] = [];
    try {
      const { data } = await core<{ items: { permission: string; scope: { type: string; id: string | null } }[] }>('/users/me/permissions?names=run.write');
      ids = [...new Set(data.items.filter((g) => g.scope.type === 'run' && g.scope.id).map((g) => g.scope.id!))];
    } catch {
      return base;
    }
    const all = await Promise.all(ids.slice(0, 20).map((id) => capsFor(id).catch(() => base)));
    const merge = (k: 'create' | 'handle') => [...new Set([base, ...all].flatMap((c) => c[k]))];
    return { create: base.create, handle: merge('handle'), suspended: base.suspended };
  },
  async list(f: ListFilter = {}): Promise<Thread[]> {
    const qs = new URLSearchParams();
    if (f.type) qs.set('type', f.type);
    if (f.status) qs.set('status', f.status);
    if (f.q?.trim()) qs.set('q', f.q.trim());
    if (f.run) qs.set('run', (await runRef(f.run)).id);
    qs.set('limit', '50');
    const raw = await pages<Raw>(`/threads?${qs}`);
    return Promise.all(raw.map(thread));
  },
  get: load,
  async replies(ref: string): Promise<Reply[]> {
    const t = await load(ref);
    return (await pages<Record<string, unknown>>(`/threads/${t.id}/replies?limit=50`)).map(reply);
  },
  async events(ref: string): Promise<ForumEvent[]> {
    const t = await load(ref);
    const raw = await pages<Record<string, unknown>>(`/threads/${t.id}/events?limit=50`);
    return raw.map((e) => ({
      id: String(e.id),
      actor: (e.actor as Person) ?? (e.actor_id ? person(e.actor_id, e.actor_name ?? '') : null),
      action: String(e.action),
      detail: (e.detail as Record<string, unknown>) ?? {},
      at: String(e.at ?? e.created_at ?? e.occurred_at)
    }));
  },
  async create(n: NewThread): Promise<Thread> {
    const { data } = await forum<Raw>('/threads', { method: 'POST', body: JSON.stringify(n) });
    return thread(data);
  },
  async reply(ref: string, body: string, internal = false): Promise<Reply> {
    const t = await load(ref);
    const { data } = await forum<Record<string, unknown>>(`/threads/${t.id}/replies`, { method: 'POST', body: JSON.stringify({ body, internal }) });
    return reply(data);
  },
  edit: (ref: string, patch: { title?: string; body?: string }) => change(ref, '', patch),
  status: (ref: string, status: string, resolution?: string) => change(ref, '/status', resolution ? { status, resolution } : { status }),
  assign: (ref: string, assignee: string | null) => change(ref, '/assign', { assignee }),
  async replyStatus(id: string, status: Reply['status']): Promise<void> {
    // A reply's ETag comes only with the reply that one wrote, and the list sends
    // none, so the moderator's change uses If-Match: * (any version).
    await forum(`/replies/${encodeURIComponent(id)}/status`, { method: 'POST', body: JSON.stringify({ status }), match: '*' });
  },
  async runName(run: RunRef): Promise<RunRef> {
    try {
      return await runRef(run.short ?? run.id);
    } catch {
      return run;
    }
  },
  async myRuns(): Promise<RunRef[]> {
    if (!token.get()) return [];
    const { data } = await core<{ items: { run: RunRef; status: string }[] }>('/users/me/enrolments');
    const out: RunRef[] = [];
    for (const e of data.items ?? []) out.push(await this.runName(e.run));
    return out;
  }
};
