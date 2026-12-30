// Live client: the forum service (api repo, final-api / forums, /forum/api/v1, on
// pgdb's forum database) and, for who is signed in, names and Runs, the Core API.
//
// The service answers flat (author_id and author_name, run_id, assignee_id ...).
// thread() and reply() turn that into the shapes of types.ts, so the screens follow
// docs/forum/ui.md. can, the ETags and the names come from the service.
import type { Attachment, Caps, ForumEvent, Infraction, ListFilter, NewInfraction, NewThread, Person, Reply, RunRef, Thread } from './types.ts';
import { isLive, isUuid } from './types.ts';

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

// Words for a problem of the service (api.md section 5), by its type. Where the
// service's own detail says more (who may not do what, an appeal already open),
// it is shown as it comes.
function words(status: number, type: string, p: Record<string, unknown>): string {
  const errors = (p.errors as { message?: string }[] | undefined) ?? [];
  const detail = typeof p.detail === 'string' && p.detail.trim() ? p.detail.trim() : '';
  switch (type) {
    case 'not-found': return 'Not found. The thread does not exist, or you may not see it.';
    case 'thread-closed': return 'This thread is closed to replies.';
    case 'invalid-transition': return detail || 'That change is not allowed now.';
    case 'target-not-found': return 'The post you report is not in this Run, or you cannot see it.';
    case 'unauthenticated': return 'Your sign-in is no longer valid. Sign in again.';
    case 'user-suspended': return 'Your account is suspended. You can still file and follow your own grievances.';
    case 'user-erased': return 'This account was erased.';
    case 'precondition-failed': return 'Someone changed this meanwhile. It was loaded again: check and try once more.';
    case 'precondition-required': return 'The page had no version of this to send. Reload and try again.';
    case 'rate-limited': return 'Too many posts. Wait a minute and try again.';
    case 'idempotency-in-progress': return 'The same request is still being sent. Wait a moment.';
    case 'service-unavailable': return 'The forum cannot reach Core right now, so it shows nothing. Try again soon.';
    case 'validation': return errors[0]?.message ?? (detail || 'Check the form.');
    case 'forbidden': return detail || 'You may not do that.';
    case 'service-unavailable-storage': return 'Files cannot be attached right now: the file storage is not set up.';
  }
  return detail || String(p.title ?? `The forum answered ${status}.`);
}

// The version of each thread and infraction last read, for If-Match.
const etags = new Map<string, string>();

type Init = RequestInit & { match?: string; idempotent?: boolean };
// A post whose answer was lost (no connection, or the server failed) may have
// been saved. Sending the same post again reuses its Idempotency-Key, so the
// service answers with the saved result instead of making a second one. A new
// text, or a clear answer, starts a new key.
const retryKeys = new Map<string, string>();
async function call<T>(base: string, path: string, init: Init = {}): Promise<{ data: T; etag: string | null }> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (init.body) headers['Content-Type'] = 'application/json';
  const who = token.get();
  if (who) headers.Authorization = `Bearer ${who}`;
  const same = `${who} ${init.method ?? 'GET'} ${base}${path} ${typeof init.body === 'string' ? init.body : ''}`;
  if (init.idempotent) headers['Idempotency-Key'] = retryKeys.get(same) ?? crypto.randomUUID();
  if (init.match) headers['If-Match'] = init.match;
  const keep = () => init.idempotent && retryKeys.set(same, headers['Idempotency-Key']);
  retryKeys.delete(same);
  let res: Response;
  try {
    res = await fetch(base + path, { ...init, headers, cache: 'no-store' });
  } catch {
    keep();
    throw new ForumError(0, 'network', `Could not reach ${base}. Check the connection and try again.`);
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
    let type = String(p.type ?? '').split('/').pop() ?? '';
    // Keep the key only where the post may still be saved: a server failure, or the
    // same post still running. Any other refusal (a locked thread, say) is final for
    // this key, so the next send after a change gets a new key and a new answer.
    if (res.status >= 500 || type === 'idempotency-in-progress') keep();
    if (type === 'service-unavailable' && /attachment|storage/i.test(String(p.detail ?? ''))) type = 'service-unavailable-storage';
    throw new ForumError(res.status, type, words(res.status, type, p));
  }
  return { data: data as T, etag: res.headers.get('ETag') };
}
const forum = <T>(path: string, init?: Init) => call<T>(FORUM, path, init);
const core = <T>(path: string, init?: Init) => call<T>(CORE, path, init);
const post = (body: unknown, more: Init = {}): Init => ({ method: 'POST', body: JSON.stringify(body), ...more });

// ---- Names ----
// Every name the service or Core gave is kept, so an id elsewhere (a note's
// readers, an event) can be shown by name. Core's /users/lookup is asked for the
// rest; it answers only for the people the caller may see.
const known = new Map<string, string>();
const remember = (id: unknown, name: unknown) => {
  if (typeof id === 'string' && id && typeof name === 'string' && name.trim()) known.set(id, name);
};
export const unnamed = (id: string) => `User ${id.slice(-6)}`;
const person = (id: unknown, name: unknown, fallback = 'Unknown user'): Person => {
  remember(id, name);
  const key = String(id ?? '');
  return { id: key, display_name: (typeof name === 'string' && name.trim()) || known.get(key) || fallback };
};
const askedCore = new Set<string>();
async function lookup(ids: string[]): Promise<void> {
  const want = [...new Set(ids)].filter((id) => isUuid(id) && !known.has(id) && !askedCore.has(id)).slice(0, 100);
  if (!want.length || !CORE) return;
  want.forEach((id) => askedCore.add(id));
  try {
    const { data } = await core<{ items: { id: string; display_name: string }[] }>('/users/lookup', post({ ids: want }));
    for (const u of data.items ?? []) remember(u.id, u.display_name);
  } catch {
    // Not allowed or not reachable: the ids are shown in short.
  }
}
const named = (id: string): Person => ({ id, display_name: known.get(id) ?? unnamed(id) });

// ---- Shapes ----

type Raw = Record<string, unknown> & { id: string; ref: string };

// Caps of the caller, per Run, for a thread that comes without can (none should now).
let meNow: Person | null = null;
const capCache = new Map<string, Promise<Caps>>();
function capsFor(run?: string): Promise<Caps> {
  const key = run ?? '';
  if (!capCache.has(key))
    capCache.set(key, forum<Caps>(`/me/capabilities${run ? `?run=${encodeURIComponent(run)}` : ''}`).then((r) => ({ ...r.data, infraction_record: !!r.data.infraction_record })));
  return capCache.get(key)!;
}

async function thread(raw: Raw): Promise<Thread> {
  const audienceIds = Array.isArray(raw.audience) ? (raw.audience as unknown[]).map(String) : [];
  const partIds = Array.isArray(raw.participants) ? (raw.participants as unknown[]).map(String) : [];
  const rp = raw.reported_post as Record<string, unknown> | undefined | null;
  if (rp) remember(rp.author_id, rp.author_name);
  // The service names the readers, the invited people and the reported author
  // (names: id to name). Core is asked only for those it did not name.
  for (const [id, n] of Object.entries((raw.names as Record<string, unknown> | undefined) ?? {})) remember(id, n);
  await lookup([...audienceIds, ...partIds, ...(rp?.author_id ? [String(rp.author_id)] : [])]);
  // An older service gave reported_post no author_name: then the reported thread has it.
  if (rp?.author_id && !known.has(String(rp.author_id)) && raw.target_thread_id)
    await forum<Raw>(`/threads/${encodeURIComponent(String(raw.target_thread_id))}`).then(({ data }) => remember(data.author_id, data.author_name)).catch(() => {});
  const t: Thread = {
    id: raw.id,
    ref: raw.ref,
    type: raw.type as Thread['type'],
    run: (raw.run as RunRef | null) ?? (raw.run_id ? { id: String(raw.run_id) } : null),
    subject: (raw.subject as Thread['subject']) ?? (raw.subject_type ? { type: String(raw.subject_type), ref: String(raw.subject_ref) } : null),
    target: (raw.target as Thread['target']) ?? (raw.target_reply_id ? { kind: 'reply', id: String(raw.target_reply_id) } : raw.target_thread_id ? { kind: 'thread', id: String(raw.target_thread_id) } : null),
    audience: audienceIds.map(named),
    author: (raw.author as Person) ?? person(raw.author_id, raw.author_name),
    participants: partIds,
    participant_people: partIds.map(named),
    title: String(raw.title ?? ''),
    body: String(raw.body ?? ''),
    status: String(raw.status),
    assignee: (raw.assignee as Person | null) ?? (raw.assignee_id ? person(raw.assignee_id, raw.assignee_name, 'Assigned') : null),
    ack_due_at: (raw.ack_due_at as string) ?? null,
    due_at: (raw.due_at as string) ?? null,
    acknowledged_at: (raw.acknowledged_at as string) ?? null,
    resolution: (raw.resolution as string) ?? null,
    resolved_at: (raw.resolved_at as string) ?? null,
    closed_at: (raw.closed_at as string) ?? null,
    edited_at: (raw.edited_at as string) ?? null,
    reply_count: typeof raw.reply_count === 'number' ? raw.reply_count : null,
    last_activity_at: String(raw.last_activity_at ?? raw.created_at),
    created_at: String(raw.created_at),
    can: raw.can as Thread['can'],
    reported_post: rp
      ? { author: rp.author_id ? named(String(rp.author_id)) : { id: '', display_name: 'The writer' }, title: (rp.title as string) ?? null, body: String(rp.body ?? ''), posted_at: (rp.posted_at as string) ?? null }
      : null,
    infraction_id: (raw.infraction_id as string) ?? null,
    warnings: Array.isArray(raw.warnings) ? (raw.warnings as unknown[]).map(String) : undefined
  };
  if (t.reported_post && t.target) t.target = { ...t.target, excerpt: t.reported_post.body };
  if (!t.can) {
    // Older service builds send no can: work it out from /me/capabilities, for
    // the buttons only. The service still decides.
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
  created_at: String(raw.created_at),
  etag: (raw.etag as string) ?? null,
  can: raw.can ? { edit: !!(raw.can as Record<string, unknown>).edit, moderate: !!(raw.can as Record<string, unknown>).moderate } : undefined
});

function infraction(raw: Record<string, unknown>): Infraction {
  return {
    id: String(raw.id),
    ref: String(raw.ref),
    user: person(raw.user_id, raw.user_name),
    run_id: (raw.run_id as string) ?? null,
    report_id: (raw.report_id as string) ?? null,
    reason: raw.reason as Infraction['reason'],
    body: String(raw.body ?? ''),
    recorded_by: person(raw.recorded_by, raw.recorded_by_name),
    status: raw.status === 'overturned' ? 'overturned' : 'active',
    overturned_at: (raw.overturned_at as string) ?? null,
    created_at: String(raw.created_at)
  };
}

// Lists: at most 10 pages. Replies and history: all of them (ALL pages).
const ALL = 1000;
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

// A Run by its UUID or short form, with its name, from Core.
const runIds = new Map<string, RunRef>();
async function runRef(run: string): Promise<RunRef> {
  if (runIds.has(run)) return runIds.get(run)!;
  const { data } = await core<{ id: string; short: string; name: string; course?: { title: string } }>(`/runs/${encodeURIComponent(run)}`);
  const r = { id: data.id, short: data.short, name: data.course ? `${data.course.title}, ${data.name}` : data.name };
  runIds.set(r.id, r);
  runIds.set(r.short, r);
  return r;
}

const refIds = new Map<string, string>();
// load is the read the page shows: only it keeps the version (ETag) for If-Match.
async function load(ref: string): Promise<Thread> {
  const { data, etag } = await forum<Raw>(`/threads/${encodeURIComponent(ref)}`);
  refIds.set(data.ref, data.id);
  if (etag) etags.set(data.id, etag);
  return thread(data);
}
// The id of a thread, for the calls that only need it (replies, files, history).
// It never keeps a version: a read the page does not show must not make a later
// change look as if it was made on the newest thread.
async function idOf(ref: string): Promise<string> {
  if (refIds.has(ref)) return refIds.get(ref)!;
  if (isUuid(ref)) return ref;
  const { data } = await forum<Raw>(`/threads/${encodeURIComponent(ref)}`);
  refIds.set(data.ref, data.id);
  return data.id;
}
// A change to a thread sends the version this page last read (If-Match). If
// someone changed it since, the service answers 412 and the page loads again,
// so a handler never decides on a thread they have not seen.
async function change(ref: string, path: string, body: unknown, method = 'POST'): Promise<Thread> {
  const id = await idOf(ref);
  if (!etags.has(id)) throw new ForumError(428, 'precondition-required', words(428, 'precondition-required', {}));
  const { data, etag } = await forum<Raw>(`/threads/${encodeURIComponent(id)}${path}`, { method, body: JSON.stringify(body), match: etags.get(id) });
  if (etag) etags.set(data.id, etag);
  return thread(data);
}

export const liveApi = {
  async me(): Promise<Person | null> {
    if (!token.get()) return (meNow = null);
    const { data } = await core<{ id: string; display_name: string | null; email: string }>('/users/me');
    capCache.clear();
    meNow = { id: data.id, display_name: data.display_name ?? data.email };
    remember(meNow.id, meNow.display_name);
    return meNow;
  },
  // Without a Run, the service answers for the platform only. A Run's authors
  // handle its content reports, and a Run's moderators its reports, so their Runs
  // (run-scoped grants in Core) are asked too, and the answers merged: this
  // decides which queue tabs and links show.
  async caps(run?: string): Promise<Caps> {
    const base = await capsFor(run);
    if (run || !token.get()) return base;
    let ids: string[] = [];
    try {
      const { data } = await core<{ items: { permission: string; scope: { type: string; id: string | null } }[] }>('/users/me/permissions?names=run.write,report.handle,infraction.record,note.create');
      ids = [...new Set(data.items.filter((g) => g.scope.type === 'run' && g.scope.id).map((g) => g.scope.id!))];
    } catch {
      return base;
    }
    const all = await Promise.all(ids.slice(0, 20).map((id) => capsFor(id).catch(() => base)));
    const merge = (k: 'create' | 'handle') => [...new Set([base, ...all].flatMap((c) => c[k]))];
    return { create: merge('create'), handle: merge('handle'), suspended: base.suspended, infraction_record: [base, ...all].some((c) => c.infraction_record) };
  },
  async list(f: ListFilter = {}): Promise<Thread[]> {
    const qs = new URLSearchParams();
    if (f.type) qs.set('type', f.type);
    if (f.status) qs.set('status', f.status);
    if (f.q?.trim()) qs.set('q', f.q.trim());
    if (f.run) qs.set('run', (await runRef(f.run)).id);
    if (f.mine) qs.set('mine', 'true');
    qs.set('limit', '100');
    const raw = await pages<Raw>(`/threads?${qs}`);
    return Promise.all(raw.map(thread));
  },
  get: load,
  // Every reply, not a first few pages: a new reply comes last (oldest first).
  async replies(ref: string): Promise<Reply[]> {
    const id = await idOf(ref);
    return (await pages<Record<string, unknown>>(`/threads/${id}/replies?limit=100`, ALL)).map(reply);
  },
  async events(ref: string): Promise<ForumEvent[]> {
    const id = await idOf(ref);
    const raw = await pages<Record<string, unknown>>(`/threads/${id}/events?limit=100`, ALL);
    return raw.map((e) => {
      const names = (e.names as Record<string, string> | undefined) ?? {};
      for (const [id, n] of Object.entries(names)) remember(id, n);
      return {
        id: String(e.id),
        actor: (e.actor as Person) ?? (e.actor_id ? person(e.actor_id, e.actor_name, 'Someone') : null),
        action: String(e.action),
        detail: (e.detail as Record<string, unknown>) ?? {},
        names,
        reply_id: (e.reply_id as string) ?? null,
        at: String(e.at ?? e.created_at ?? e.occurred_at)
      };
    });
  },
  async create(n: NewThread): Promise<Thread> {
    const body: Record<string, unknown> = { type: n.type, title: n.title, body: n.body };
    if (n.run) body.run = n.run;
    if (n.target) body.target = n.target;
    if (n.subject) body.subject = n.subject;
    if (n.audience?.length) body.audience = n.audience;
    if (n.reason) body.reason = n.reason;
    if (n.infraction_id) body.infraction_id = n.infraction_id;
    const { data, etag } = await forum<Raw>('/threads', post(body, { idempotent: true }));
    if (etag) etags.set(data.id, etag);
    return thread(data);
  },
  async reply(ref: string, body: string, internal = false): Promise<Reply> {
    const id = await idOf(ref);
    const { data } = await forum<Record<string, unknown>>(`/threads/${id}/replies`, post({ body, internal }, { idempotent: true }));
    return reply(data);
  },
  edit: (ref: string, patch: { title?: string; body?: string }) => change(ref, '', patch, 'PATCH'),
  status: (ref: string, status: string, resolution?: string) => change(ref, '/status', resolution ? { status, resolution } : { status }),
  assign: (ref: string, assignee: string | null) => change(ref, '/assign', { assignee }),
  // A reply's own version comes with it in the list: a change made by someone
  // else meanwhile gives 412, and the page loads again.
  async replyStatus(r: Pick<Reply, 'id' | 'etag'>, status: Reply['status']): Promise<void> {
    if (!r.etag) throw new ForumError(428, 'precondition-required', words(428, 'precondition-required', {}));
    await forum(`/replies/${encodeURIComponent(r.id)}/status`, { method: 'POST', body: JSON.stringify({ status }), match: r.etag });
  },
  async editReply(r: Pick<Reply, 'id' | 'etag'>, body: string): Promise<void> {
    if (!r.etag) throw new ForumError(428, 'precondition-required', words(428, 'precondition-required', {}));
    await forum(`/replies/${encodeURIComponent(r.id)}`, { method: 'PATCH', body: JSON.stringify({ body }), match: r.etag });
  },

  // ---- Invited people (handlers only; not on discussions or notes) ----
  setParticipants: (ref: string, users: string[]) => change(ref, '/participants', { users }, 'PUT'),

  // ---- Files ----
  async attachments(ref: string): Promise<Attachment[]> {
    const id = await idOf(ref);
    const { data } = await forum<{ items: Attachment[] }>(`/threads/${id}/attachments`);
    return data.items ?? [];
  },
  // Ask the service for an upload, then send the file to the storage URL it gives.
  // The file stays "pending" until the scanner marks it clean.
  async attach(ref: string, file: File, replyId?: string): Promise<Attachment> {
    const id = await idOf(ref);
    const digest = await crypto.subtle.digest('SHA-256', await file.arrayBuffer());
    const sha256 = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
    const body = { name: file.name, content_type: file.type, size_bytes: file.size, sha256, ...(replyId ? { reply_id: replyId } : {}) };
    const { data } = await forum<{ attachment: Attachment; upload: { url: string; method: string; headers?: Record<string, string> } }>(`/threads/${id}/attachments`, post(body, { idempotent: true }));
    let res: Response;
    try {
      res = await fetch(data.upload.url, { method: data.upload.method || 'PUT', headers: data.upload.headers ?? {}, body: file });
    } catch {
      throw new ForumError(0, 'network', 'The file could not be sent to the file storage. Try again.');
    }
    if (!res.ok) throw new ForumError(res.status, 'upload', `The file storage refused the file (${res.status}). Try again.`);
    return data.attachment;
  },
  // A short-lived link, only for a clean file.
  async download(id: string): Promise<string> {
    const { data } = await forum<{ url: string }>(`/attachments/${encodeURIComponent(id)}/download`);
    return data.url;
  },

  // ---- Infractions ----
  async infractions(f: { user?: string; run?: string; status?: string } = {}): Promise<Infraction[]> {
    const qs = new URLSearchParams();
    if (f.user) qs.set('user', f.user);
    if (f.run) qs.set('run', f.run);
    if (f.status) qs.set('status', f.status);
    qs.set('limit', '50');
    return (await pages<Record<string, unknown>>(`/infractions?${qs}`)).map(infraction);
  },
  async infraction(id: string): Promise<Infraction> {
    const { data, etag } = await forum<Record<string, unknown>>(`/infractions/${encodeURIComponent(id)}`);
    if (etag) etags.set(String(data.id), etag);
    return infraction(data);
  },
  async recordInfraction(n: NewInfraction): Promise<Infraction> {
    const { data, etag } = await forum<Record<string, unknown>>('/infractions', post(n, { idempotent: true }));
    if (etag) etags.set(String(data.id), etag);
    return infraction(data);
  },
  // With the version the page read (as for threads): if it was overturned or
  // changed meanwhile, the service refuses and the page loads again.
  async overturn(id: string): Promise<Infraction> {
    const match = etags.get(id);
    if (!match) throw new ForumError(428, 'precondition-required', words(428, 'precondition-required', {}));
    const { data, etag } = await forum<Record<string, unknown>>(`/infractions/${encodeURIComponent(id)}/overturn`, { method: 'POST', match });
    if (etag) etags.set(String(data.id), etag);
    return infraction(data);
  },

  // ---- People, for a note's readers ----
  // Who could read a note in this Run, as far as the caller may know: the Run's
  // role holders (Core, needs role.read there) and the people of its forum threads.
  async runPeople(run: string): Promise<Person[]> {
    const r = await runRef(run);
    const ids = new Set<string>();
    try {
      const { data } = await core<{ items: { user: string }[] }>(`/role-grants?scope_type=run&scope_id=${encodeURIComponent(r.id)}&active=true`);
      for (const g of data.items ?? []) ids.add(g.user);
    } catch {
      // Not allowed: only the forum's own people below.
    }
    try {
      const threads = await this.list({ run: r.id });
      for (const t of threads) {
        ids.add(t.author.id);
        if (t.assignee) ids.add(t.assignee.id);
        t.audience.forEach((a) => ids.add(a.id));
      }
      // And who replied, in its latest discussions (at most 20, one page each).
      const recent = threads.filter((t) => t.type === 'discussion').slice(0, 20);
      const lists = await Promise.all(recent.map((t) => forum<{ items: Record<string, unknown>[] }>(`/threads/${t.id}/replies?limit=50`).then((x) => x.data.items).catch(() => [])));
      for (const raw of lists.flat()) ids.add(reply(raw).author.id);
    } catch {
      // Nothing more.
    }
    if (meNow) ids.delete(meNow.id);
    await lookup([...ids]);
    return [...ids].filter(isUuid).map(named).sort((a, b) => a.display_name.localeCompare(b.display_name));
  },
  // An exact email, through Core (needs user.read or a role.grant permission).
  async findByEmail(email: string): Promise<Person> {
    try {
      const { data } = await core<{ id: string; name: string | null }>('/users/search', post({ email: email.trim() }));
      await lookup([data.id]);
      return { id: data.id, display_name: known.get(data.id) ?? data.name ?? email.trim() };
    } catch (e) {
      if (e instanceof ForumError && e.status === 403) throw new ForumError(403, 'forbidden', 'You may not look people up by email. Pick them from the list, or paste their user id.');
      if (e instanceof ForumError && e.status === 404) throw new ForumError(404, 'not-found', 'Nobody has that email address.');
      throw e;
    }
  },
  async person(id: string): Promise<Person> {
    await lookup([id]);
    return named(id.trim().toLowerCase());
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
