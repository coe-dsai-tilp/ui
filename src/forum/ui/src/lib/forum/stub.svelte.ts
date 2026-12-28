// Stub data for the forum prototype (docs/forum/ui.md, Stub data and personas).
// It applies the visibility rules of docs/forum/data-model.md itself, so each
// persona sees what the service would show them. Nothing here is sent anywhere.
import type { Caps, ForumEvent, ListFilter, NewThread, Person, Reply, RunRef, Thread, ThreadType } from './types.ts';
import { isLive, needsResolution, nextStatuses } from './types.ts';

export const runs: (RunRef & { short: string; name: string; course: string })[] = [
  { id: 'run-b71-001', short: 'b71-001', name: 'Winter 2026', course: 'Python for Everyone' },
  { id: 'run-a3f-0b2', short: 'a3f-0b2', name: 'Jan 2027 batch', course: 'Introduction to Signals' }
];

// The people of migrations.md: two learners of one Run, a learner of another, a
// forum moderator, an author, a course moderator, a grievance officer and a
// platform admin. Display names only: the forum never shows a legal name.
type Persona = Person & { key: string; about: string; learnerOf: string[]; authorOf: string[]; perms: string[] };
export const people: Persona[] = [
  { key: 'asha', id: 'u-asha', display_name: 'Asha', about: 'learner, Python Winter 2026', learnerOf: ['b71-001'], authorOf: [], perms: ['post.read', 'post.create'] },
  { key: 'ravi', id: 'u-ravi', display_name: 'Ravi', about: 'learner, Python Winter 2026', learnerOf: ['b71-001'], authorOf: [], perms: ['post.read', 'post.create'] },
  { key: 'kiran', id: 'u-kiran', display_name: 'Kiran', about: 'learner, Signals Jan 2027', learnerOf: ['a3f-0b2'], authorOf: [], perms: ['post.read', 'post.create'] },
  { key: 'meera', id: 'u-meera', display_name: 'Meera (moderator)', about: 'forum moderator', learnerOf: [], authorOf: [], perms: ['post.read', 'post.create', 'post.moderate', 'report.handle'] },
  { key: 'priya', id: 'u-priya', display_name: 'Patient Priya', about: 'author, Python Winter 2026', learnerOf: [], authorOf: ['b71-001'], perms: ['post.read', 'note.create'] },
  { key: 'vikram', id: 'u-vikram', display_name: 'Vikram (course moderator)', about: 'course moderator', learnerOf: [], authorOf: [], perms: ['post.read', 'note.create', 'run.approve'] },
  { key: 'gopal', id: 'u-gopal', display_name: 'Grievance Officer', about: 'grievance officer', learnerOf: [], authorOf: [], perms: ['grievance.handle'] },
  { key: 'admin', id: 'u-admin', display_name: 'Platform admin', about: 'platform admin', learnerOf: [], authorOf: [], perms: ['note.read', 'note.create', 'user.suspend'] }
];
export const personaKeys = ['visitor', ...people.map((p) => p.key)];

export const stub = $state({ persona: 'asha' });
const me = () => people.find((p) => p.key === stub.persona) ?? null;
const person = (key: string): Person => {
  const p = people.find((x) => x.key === key)!;
  return { id: p.id, display_name: p.display_name };
};

// Answers are plain copies, never the live state (structuredClone fails on $state proxies).
const copy = <T>(x: T): T => JSON.parse(JSON.stringify(x));
const H = 3600_000;
const now = Date.now();
const at = (hoursAgo: number) => new Date(now - hoursAgo * H).toISOString();

type Row = Omit<Thread, 'can' | 'reply_count'> & { run_short: string | null };
let seq = 20;

function row(p: Partial<Row> & Pick<Row, 'ref' | 'type' | 'title' | 'body' | 'author'>): Row {
  return {
    id: `t-${p.ref}`,
    run: null,
    run_short: null,
    subject: null,
    target: null,
    audience: null,
    participants: [],
    status: 'open',
    assignee: null,
    ack_due_at: null,
    due_at: null,
    acknowledged_at: null,
    resolution: null,
    resolved_at: null,
    closed_at: null,
    edited_at: null,
    last_activity_at: at(1),
    created_at: at(2),
    ...p
  };
}
const inRun = (short: string) => {
  const r = runs.find((x) => x.short === short)!;
  return { run: { id: r.id, short: r.short, name: r.name }, run_short: short };
};

const db = $state<{ threads: Row[]; replies: Reply[]; events: (ForumEvent & { thread: string })[] }>({
  threads: [
    row({ ref: 'DIS-2026-000001', type: 'discussion', ...inRun('b71-001'), author: person('asha'), title: 'Week 1: list or tuple?', body: 'When should I use a tuple instead of a list? The lesson uses both.', created_at: at(30), last_activity_at: at(3) }),
    row({ ref: 'DIS-2026-000002', type: 'discussion', ...inRun('b71-001'), author: person('ravi'), title: 'Is the Friday quiz open book?', body: 'Can we keep the notes open during the quiz on Friday?', created_at: at(20), last_activity_at: at(18) }),
    row({ ref: 'DIS-2026-000003', type: 'discussion', ...inRun('b71-001'), author: person('ravi'), title: 'Old thread about the setup', body: 'Python 3.12 installed fine for me on Windows.', status: 'locked', created_at: at(200), last_activity_at: at(150) }),
    row({ ref: 'DIS-2026-000004', type: 'discussion', ...inRun('a3f-0b2'), author: person('kiran'), title: 'What does aliasing sound like?', body: 'Is there an audio example of aliasing?', created_at: at(10), last_activity_at: at(10) }),
    row({ ref: 'RPT-2026-000001', type: 'post_report', ...inRun('b71-001'), author: person('asha'), title: 'Rude reply', body: 'This reply calls another learner names.', target: { kind: 'reply', id: 'r-3', excerpt: 'Only a fool would ask this.' }, status: 'resolved', resolution: 'The reply is hidden. It broke the rule on respect.', resolved_at: at(5), assignee: person('meera'), created_at: at(8), last_activity_at: at(5) }),
    row({ ref: 'CPR-2026-000001', type: 'content_report', ...inRun('b71-001'), author: person('asha'), title: 'No captions on lesson 2', body: 'The video of lesson 2 has no captions, so I cannot follow it.', subject: { type: 'item', ref: 'b71-001-02' }, created_at: at(26), last_activity_at: at(26) }),
    row({ ref: 'GRV-2026-000001', type: 'grievance', author: person('asha'), title: 'Wrong name on my certificate', body: 'My certificate for the July course shows a wrong spelling of my name.', status: 'in_progress', assignee: person('gopal'), ack_due_at: at(380), acknowledged_at: at(390), due_at: at(20), created_at: at(400), last_activity_at: at(40) }),
    row({ ref: 'GRV-2026-000002', type: 'grievance', author: person('ravi'), title: 'I was charged twice', body: 'The fee for the course was taken twice from my account.', ack_due_at: new Date(now + 20 * H).toISOString(), due_at: new Date(now + 15 * 24 * H).toISOString(), created_at: at(4), last_activity_at: at(4) }),
    row({ ref: 'NOT-2026-000001', type: 'staff_note', ...inRun('b71-001'), author: person('vikram'), audience: 'The authors of Python for Everyone, Winter 2026', title: 'Run sent back: add captions', body: 'Lesson 2 needs captions before the Run can be approved again.', created_at: at(48), last_activity_at: at(48) })
  ],
  replies: [
    { id: 'r-1', thread: 't-DIS-2026-000001', author: person('ravi'), body: 'A tuple cannot change, so use it for things that stay fixed, like a date.', internal: false, status: 'visible', edited_at: null, created_at: at(6) },
    { id: 'r-2', thread: 't-DIS-2026-000001', author: person('asha'), body: 'Thanks, that helps.', internal: false, status: 'visible', edited_at: null, created_at: at(3) },
    { id: 'r-3', thread: 't-DIS-2026-000002', author: person('kiran'), body: 'Only a fool would ask this.', internal: false, status: 'hidden', edited_at: null, created_at: at(19) },
    { id: 'r-4', thread: 't-DIS-2026-000002', author: person('asha'), body: 'The course page says notes are allowed.', internal: false, status: 'visible', edited_at: null, created_at: at(18) },
    { id: 'r-5', thread: 't-GRV-2026-000001', author: person('gopal'), body: 'We have asked the certificate team to check your record.', internal: false, status: 'visible', edited_at: null, created_at: at(380) },
    { id: 'r-6', thread: 't-GRV-2026-000001', author: person('gopal'), body: 'Legal name in Core matches. The certificate used an old display name.', internal: true, status: 'visible', edited_at: null, created_at: at(40) }
  ],
  events: [
    { id: 'e-1', thread: 't-GRV-2026-000001', actor: person('gopal'), action: 'assign', detail: { to: 'Grievance Officer' }, at: at(391) },
    { id: 'e-2', thread: 't-GRV-2026-000001', actor: person('gopal'), action: 'status', detail: { from: 'open', to: 'in_progress' }, at: at(390) },
    { id: 'e-3', thread: 't-RPT-2026-000001', actor: person('meera'), action: 'status', detail: { from: 'open', to: 'resolved' }, at: at(5) }
  ]
});

// ---- Who may do what (data-model.md, Visibility) ----

function handles(p: Persona | null, t: Pick<Row, 'type' | 'run_short'>): boolean {
  if (!p) return false;
  if (t.type === 'discussion' || t.type === 'post_report') return p.perms.includes('post.moderate') || p.perms.includes('report.handle');
  if (t.type === 'content_report') return !!t.run_short && p.authorOf.includes(t.run_short);
  if (t.type === 'grievance') return p.perms.includes('grievance.handle');
  if (t.type === 'staff_note') return p.perms.includes('note.read');
  return false;
}
const member = (p: Persona, short: string | null) => !!short && (p.learnerOf.includes(short) || p.authorOf.includes(short));

function sees(p: Persona | null, t: Row): boolean {
  if (!p) return false;
  if (handles(p, t) || t.author.id === p.id || t.participants.includes(p.id)) return true;
  if (t.type === 'discussion') return member(p, t.run_short) && t.status !== 'hidden' && t.status !== 'removed';
  if (t.type === 'staff_note') return !!t.run_short && p.authorOf.includes(t.run_short);
  return false;
}

function can(p: Persona | null, t: Row) {
  const mine = !!p && t.author.id === p.id;
  const handle = handles(p, t);
  const replyOk = t.type === 'discussion' ? t.status === 'open' && !!p && (member(p, t.run_short) || handle) && p.perms.includes('post.create') || (handle && t.status === 'open') : isLive(t) || (t.type === 'staff_note' && t.status === 'open');
  return {
    reply: !!p && replyOk && (t.type === 'discussion' || mine || handle || t.participants.includes(p.id) || t.type === 'staff_note'),
    edit: mine && t.type === 'discussion' && t.status === 'open',
    withdraw: mine && ['post_report', 'content_report', 'grievance'].includes(t.type) && isLive(t),
    handle
  };
}

function visibleReplies(p: Persona | null, t: Row): Reply[] {
  const handle = handles(p, t);
  return db.replies
    .filter((r) => r.thread === t.id && (!r.internal || handle))
    // A hidden or removed post: handlers see it, its author sees a placeholder, nobody else sees it.
    .filter((r) => r.status === 'visible' || handle || r.author.id === p?.id)
    .map((r) => (r.status !== 'visible' && !handle ? { ...r, body: '' } : r));
}

function out(t: Row): Thread {
  const p = me();
  const { run_short: _, ...rest } = t;
  return { ...copy(rest), reply_count: visibleReplies(p, t).length, can: can(p, t) };
}

class Problem extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}
const find = (ref: string) => {
  const t = db.threads.find((x) => x.ref === ref || x.id === ref);
  if (!t || !sees(me(), t)) throw new Problem(404, 'Not found. The thread does not exist, or you may not see it.');
  return t;
};
const signedIn = () => {
  const p = me();
  if (!p) throw new Problem(401, 'Sign in to use the forum.');
  return p;
};
const event = (t: Row, action: string, detail: Record<string, unknown>) =>
  db.events.push({ id: `e-${++seq}`, thread: t.id, actor: person(me()!.key), action, detail, at: new Date().toISOString() });
const wait = () => new Promise((r) => setTimeout(r, 120));

// ---- The same calls as the live client ----

export const stubApi = {
  async me(): Promise<Person | null> {
    const p = me();
    return p ? { id: p.id, display_name: p.display_name } : null;
  },
  async caps(run?: string): Promise<Caps> {
    const p = me();
    if (!p) return { create: [], handle: [], suspended: false };
    const create: string[] = [];
    if (!run || member(p, run)) {
      if (p.perms.includes('post.create') && (!run || p.learnerOf.includes(run))) create.push('discussion');
    }
    if (p.perms.includes('post.read')) create.push('post_report');
    if (!run || member(p, run) || p.learnerOf.length) create.push('content_report');
    create.push('grievance');
    if (p.perms.includes('note.create')) create.push('staff_note');
    const handle = (['discussion', 'post_report', 'content_report', 'grievance', 'staff_note'] as ThreadType[]).filter((type) =>
      run ? handles(p, { type, run_short: run }) : type === 'content_report' ? p.authorOf.length > 0 : handles(p, { type, run_short: null })
    );
    return { create, handle, suspended: false };
  },
  async list(f: ListFilter = {}): Promise<Thread[]> {
    await wait();
    signedIn();
    const q = f.q?.trim().toLowerCase();
    return db.threads
      .filter((t) => sees(me(), t))
      .filter((t) => (!f.type || t.type === f.type) && (!f.run || t.run_short === f.run) && (!f.status || t.status === f.status))
      .filter((t) => !q || `${t.title} ${t.body}`.toLowerCase().includes(q))
      .sort((a, b) => b.last_activity_at.localeCompare(a.last_activity_at))
      .map(out);
  },
  async get(ref: string): Promise<Thread> {
    await wait();
    signedIn();
    return out(find(ref));
  },
  async replies(ref: string): Promise<Reply[]> {
    const t = find(ref);
    return copy(visibleReplies(me(), t)).sort((a, b) => a.created_at.localeCompare(b.created_at));
  },
  async events(ref: string): Promise<ForumEvent[]> {
    const t = find(ref);
    if (!handles(me(), t)) throw new Problem(403, 'Only handlers see the history.');
    return copy(db.events.filter((e) => e.thread === t.id));
  },
  async create(n: NewThread): Promise<Thread> {
    await wait();
    const p = signedIn();
    const prefix = { discussion: 'DIS', post_report: 'RPT', content_report: 'CPR', grievance: 'GRV', staff_note: 'NOT' }[n.type];
    const count = db.threads.filter((t) => t.type === n.type).length + 1;
    const ref = `${prefix}-2026-${String(count).padStart(6, '0')}`;
    const r = n.run ? runs.find((x) => x.short === n.run) : undefined;
    if (n.type !== 'grievance' && n.type !== 'staff_note' && !r) throw new Problem(422, 'Choose the Run.');
    const stamp = new Date().toISOString();
    const t = row({
      ref,
      type: n.type,
      title: n.title,
      body: n.body,
      author: { id: p.id, display_name: p.display_name },
      ...(r ? inRun(r.short) : {}),
      subject: n.subject ?? null,
      audience: n.audience ?? null,
      target: n.target ? { ...n.target, excerpt: db.replies.find((x) => x.id === n.target!.id)?.body ?? null } : null,
      created_at: stamp,
      last_activity_at: stamp,
      ...(n.type === 'grievance' ? { ack_due_at: new Date(Date.now() + 24 * H).toISOString(), due_at: new Date(Date.now() + 15 * 24 * H).toISOString() } : {})
    });
    db.threads.push(t);
    return out(t);
  },
  async reply(ref: string, body: string, internal = false): Promise<Reply> {
    const p = signedIn();
    const t = find(ref);
    const c = can(p, t);
    if (!c.reply) throw new Problem(409, 'This thread is closed to replies.');
    if (internal && !c.handle) throw new Problem(403, 'Only handlers write internal replies.');
    const r: Reply = { id: `r-${++seq}`, thread: t.id, author: { id: p.id, display_name: p.display_name }, body, internal, status: 'visible', edited_at: null, created_at: new Date().toISOString() };
    db.replies.push(r);
    t.last_activity_at = r.created_at;
    return r;
  },
  async edit(ref: string, patch: { title?: string; body?: string }): Promise<Thread> {
    const t = find(ref);
    if (!can(me(), t).edit) throw new Problem(403, 'Only the author edits an open discussion.');
    Object.assign(t, patch, { edited_at: new Date().toISOString() });
    return out(t);
  },
  async status(ref: string, status: string, resolution?: string): Promise<Thread> {
    const t = find(ref);
    const c = can(me(), t);
    const allowed = status === 'withdrawn' ? c.withdraw : c.handle && nextStatuses(out(t)).includes(status);
    if (!allowed) throw new Problem(409, 'That change of status is not allowed.');
    if (needsResolution(status) && !resolution?.trim()) throw new Problem(422, 'Write the resolution.');
    if (c.handle) event(t, 'status', { from: t.status, to: status });
    if (status === 'in_progress' && !t.acknowledged_at) t.acknowledged_at = new Date().toISOString();
    if (needsResolution(status)) Object.assign(t, { resolution, resolved_at: new Date().toISOString() });
    t.status = status;
    t.last_activity_at = new Date().toISOString();
    return out(t);
  },
  async assign(ref: string, assignee: string | null): Promise<Thread> {
    const t = find(ref);
    if (!can(me(), t).handle) throw new Problem(403, 'Only handlers assign.');
    if (t.type === 'discussion' || t.type === 'staff_note') throw new Problem(422, 'Discussions and internal notes have no assignee.');
    const p = assignee ? people.find((x) => x.id === assignee) : null;
    t.assignee = p ? { id: p.id, display_name: p.display_name } : null;
    event(t, 'assign', { to: p?.display_name ?? null });
    return out(t);
  },
  async replyStatus(id: string, status: Reply['status']): Promise<void> {
    const r = db.replies.find((x) => x.id === id);
    const t = r && db.threads.find((x) => x.id === r.thread);
    if (!r || !t || !handles(me(), t)) throw new Problem(403, 'Only moderators hide or remove a post.');
    r.status = status;
    event(t, 'reply_status', { reply: id, to: status });
  },
  async runName(run: RunRef): Promise<RunRef> {
    const r = runs.find((x) => x.id === run.id || x.short === run.short);
    return r ? { id: r.id, short: r.short, name: `${r.course}, ${r.name}` } : run;
  },
  async myRuns(): Promise<RunRef[]> {
    const p = me();
    if (!p) return [];
    return runs.filter((r) => member(p, r.short) || p.perms.includes('post.moderate')).map((r) => ({ id: r.id, short: r.short, name: `${r.course}, ${r.name}` }));
  }
};

export { Problem as StubProblem };
