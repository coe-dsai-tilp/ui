// Stub data for the forum prototype (docs/forum/ui.md, Stub data and personas).
// It applies the visibility rules of docs/forum/data-model.md itself, so each
// persona sees what the service would show them. Nothing here is sent anywhere.
import type { Attachment, Caps, ForumEvent, Infraction, ListFilter, NewInfraction, NewThread, Person, Reply, RunRef, Thread, ThreadType } from './types.ts';
import { assignable, fileProblem, isLive, isUuid, MAX_AUDIENCE, MAX_PARTICIPANTS, needsResolution, nextStatuses, noCaps } from './types.ts';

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
  { key: 'meera', id: 'u-meera', display_name: 'Meera (moderator)', about: 'forum moderator', learnerOf: [], authorOf: [], perms: ['post.read', 'post.create', 'post.moderate', 'report.handle', 'infraction.record'] },
  { key: 'priya', id: 'u-priya', display_name: 'Patient Priya', about: 'author, Python Winter 2026', learnerOf: [], authorOf: ['b71-001'], perms: ['post.read', 'note.create'] },
  { key: 'dev', id: 'u-dev', display_name: 'Dev (author)', about: 'second author, Python Winter 2026', learnerOf: [], authorOf: ['b71-001'], perms: ['post.read', 'note.create'] },
  { key: 'vikram', id: 'u-vikram', display_name: 'Vikram (course moderator)', about: 'course moderator', learnerOf: [], authorOf: [], perms: ['post.read', 'note.create', 'run.approve'] },
  { key: 'gopal', id: 'u-gopal', display_name: 'Grievance Officer', about: 'grievance officer', learnerOf: [], authorOf: [], perms: ['grievance.handle'] },
  { key: 'admin', id: 'u-admin', display_name: 'Platform admin', about: 'platform admin', learnerOf: [], authorOf: [], perms: ['note.read', 'note.create', 'user.suspend', 'user.read', 'infraction.record'] }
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

type Row = Omit<Thread, 'can' | 'reply_count' | 'warnings' | 'participant_people'> & { run_short: string | null; reason?: string | null };
type StubReply = Reply & { version: number };
type StubInfraction = Omit<Infraction, 'user' | 'recorded_by'> & { user: string; recorded_by: string; version: number };
let seq = 20;

function row(p: Partial<Row> & Pick<Row, 'ref' | 'type' | 'title' | 'body' | 'author'>): Row {
  return {
    id: `t-${p.ref}`,
    run: null,
    run_short: null,
    subject: null,
    target: null,
    audience: [],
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

type StubFile = Attachment & { thread: string; url: string };
const db = $state<{ threads: Row[]; replies: StubReply[]; events: (ForumEvent & { thread: string })[]; infractions: StubInfraction[]; files: StubFile[] }>({
  threads: [
    row({ ref: 'DIS-2026-000001', type: 'discussion', ...inRun('b71-001'), author: person('asha'), title: 'Week 1: list or tuple?', body: 'When should I use a tuple instead of a list? The lesson uses both.', created_at: at(30), last_activity_at: at(3) }),
    row({ ref: 'DIS-2026-000002', type: 'discussion', ...inRun('b71-001'), author: person('ravi'), title: 'Is the Friday quiz open book?', body: 'Can we keep the notes open during the quiz on Friday?', created_at: at(20), last_activity_at: at(18) }),
    row({ ref: 'DIS-2026-000003', type: 'discussion', ...inRun('b71-001'), author: person('ravi'), title: 'Old thread about the setup', body: 'Python 3.12 installed fine for me on Windows.', status: 'locked', created_at: at(200), last_activity_at: at(150) }),
    row({ ref: 'DIS-2026-000004', type: 'discussion', ...inRun('a3f-0b2'), author: person('kiran'), title: 'What does aliasing sound like?', body: 'Is there an audio example of aliasing?', created_at: at(10), last_activity_at: at(10) }),
    row({ ref: 'RPT-2026-000001', type: 'post_report', ...inRun('b71-001'), author: person('asha'), title: 'Rude reply', body: 'This reply calls another learner names.', target: { kind: 'reply', id: 'r-3', excerpt: 'Only a fool would ask this.' }, reason: 'abuse', status: 'resolved', resolution: 'The reply is hidden. It broke the rule on respect.', resolved_at: at(5), assignee: person('meera'), created_at: at(8), last_activity_at: at(5) }),
    row({ ref: 'CPR-2026-000001', type: 'content_report', ...inRun('b71-001'), author: person('asha'), title: 'No captions on lesson 2', body: 'The video of lesson 2 has no captions, so I cannot follow it.', subject: { type: 'item', ref: 'b71-001-02' }, created_at: at(26), last_activity_at: at(26) }),
    row({ ref: 'GRV-2026-000001', type: 'grievance', author: person('asha'), title: 'Wrong name on my certificate', body: 'My certificate for the July course shows a wrong spelling of my name.', status: 'in_progress', assignee: person('gopal'), ack_due_at: at(380), acknowledged_at: at(390), due_at: at(20), created_at: at(400), last_activity_at: at(40) }),
    row({ ref: 'GRV-2026-000002', type: 'grievance', author: person('ravi'), title: 'I was charged twice', body: 'The fee for the course was taken twice from my account.', ack_due_at: new Date(now + 20 * H).toISOString(), due_at: new Date(now + 15 * 24 * H).toISOString(), created_at: at(4), last_activity_at: at(4) }),
    row({ ref: 'NOT-2026-000001', type: 'staff_note', ...inRun('b71-001'), author: person('vikram'), audience: [person('priya'), person('dev')], title: 'Run sent back: add captions', body: 'Lesson 2 needs captions before the Run can be approved again.', created_at: at(48), last_activity_at: at(48) })
  ],
  replies: [
    { id: 'r-1', thread: 't-DIS-2026-000001', author: person('ravi'), body: 'A tuple cannot change, so use it for things that stay fixed, like a date.', internal: false, status: 'visible', edited_at: null, created_at: at(6) , version: 1 },
    { id: 'r-2', thread: 't-DIS-2026-000001', author: person('asha'), body: 'Thanks, that helps.', internal: false, status: 'visible', edited_at: null, created_at: at(3) , version: 1 },
    { id: 'r-3', thread: 't-DIS-2026-000002', author: person('kiran'), body: 'Only a fool would ask this.', internal: false, status: 'hidden', edited_at: null, created_at: at(19) , version: 1 },
    { id: 'r-4', thread: 't-DIS-2026-000002', author: person('asha'), body: 'The course page says notes are allowed.', internal: false, status: 'visible', edited_at: null, created_at: at(18) , version: 1 },
    { id: 'r-5', thread: 't-GRV-2026-000001', author: person('gopal'), body: 'We have asked the certificate team to check your record.', internal: false, status: 'visible', edited_at: null, created_at: at(380) , version: 1 },
    { id: 'r-6', thread: 't-GRV-2026-000001', author: person('gopal'), body: 'Legal name in Core matches. The certificate used an old display name.', internal: true, status: 'visible', edited_at: null, created_at: at(40) , version: 1 }
  ],
  events: [
    { id: 'e-1', thread: 't-GRV-2026-000001', actor: person('gopal'), action: 'assign', detail: { from: null, to: 'u-gopal' }, names: { 'u-gopal': 'Grievance Officer' }, at: at(391) },
    { id: 'e-2', thread: 't-GRV-2026-000001', actor: person('gopal'), action: 'status', detail: { from: 'open', to: 'in_progress' }, names: {}, at: at(390) },
    { id: 'e-3', thread: 't-RPT-2026-000001', actor: person('meera'), action: 'status', detail: { from: 'open', to: 'resolved' }, names: {}, at: at(5) }
  ],
  // Kiran's rude reply (RPT-2026-000001) got a warning on record.
  infractions: [
    { id: 'i-1', ref: 'INF-2026-000001', user: 'u-kiran', run_id: 'run-b71-001', report_id: 't-RPT-2026-000001', reason: 'abuse', body: 'Calling another learner names breaks the rule on respect.', recorded_by: 'u-meera', status: 'active', overturned_at: null, created_at: at(5), version: 1 }
  ],
  // A screenshot on the overdue grievance, already checked.
  files: [
    { id: 'f-1', thread: 't-GRV-2026-000001', reply_id: null, uploaded_by: 'u-asha', name: 'certificate.png', content_type: 'image/png', size_bytes: 48213, scan_status: 'clean', created_at: at(400), url: 'data:text/plain,stub' }
  ]
});

// ---- Who may do what (data-model.md, Visibility) ----

function handles(p: Persona | null, t: Pick<Row, 'type' | 'run_short'> & { infraction_id?: string | null }): boolean {
  if (!p) return false;
  if (t.type === 'discussion' || t.type === 'post_report') return p.perms.includes('post.moderate') || p.perms.includes('report.handle');
  if (t.type === 'content_report') return !!t.run_short && p.authorOf.includes(t.run_short);
  if (t.type === 'grievance') return p.perms.includes('grievance.handle') && !(t.infraction_id && db.infractions.find((i) => i.id === t.infraction_id)?.recorded_by === p.id);
  if (t.type === 'staff_note') return p.perms.includes('note.read');
  return false;
}
// Staff at a Run: anyone who holds a staff permission there (pgdb, forum_is_staff).
const staffAt = (p: Persona, short: string | null) => p.perms.some((x) => ['note.create', 'note.read', 'post.moderate', 'report.handle', 'grievance.handle', 'infraction.record'].includes(x)) && (!short || p.authorOf.includes(short) || p.learnerOf.length === 0);
const reader = (p: Persona, t: Row) => t.type === 'staff_note' && t.audience.some((a) => a.id === p.id) && staffAt(p, t.run_short);
const member = (p: Persona, short: string | null) => !!short && (p.learnerOf.includes(short) || p.authorOf.includes(short));

function sees(p: Persona | null, t: Row): boolean {
  if (!p) return false;
  if (handles(p, t) || t.author.id === p.id || t.participants.includes(p.id)) return true;
  if (t.type === 'discussion') return member(p, t.run_short) && t.status !== 'hidden' && t.status !== 'removed';
  if (t.type === 'staff_note') return reader(p, t);
  // An appeal is seen by its handlers, never by who recorded the infraction (see handles()).
  return false;
}

function can(p: Persona | null, t: Row) {
  const mine = !!p && t.author.id === p.id;
  const handle = handles(p, t);
  const replyOk = t.type === 'discussion' ? t.status === 'open' && !!p && (member(p, t.run_short) || handle) && p.perms.includes('post.create') || (handle && t.status === 'open') : isLive(t) || (t.type === 'staff_note' && t.status === 'open');
  return {
    reply: !!p && replyOk && (t.type === 'discussion' || mine || handle || t.participants.includes(p.id) || (t.type === 'staff_note' && reader(p, t))),
    edit: mine && (t.type === 'discussion' || t.type === 'staff_note') && t.status === 'open',
    withdraw: mine && ['post_report', 'content_report', 'grievance'].includes(t.type) && isLive(t),
    handle
  };
}

const EDIT_MINUTES = 5;
const replyCan = (p: Persona | null, t: Row, r: StubReply) => ({
  edit: !!p && r.author.id === p.id && r.status === 'visible' && t.status === 'open' && Date.now() - new Date(r.created_at).getTime() < EDIT_MINUTES * 60_000,
  moderate: handles(p, t) && t.type !== 'staff_note' && !r.internal && (t.type === 'discussion' || t.type === 'post_report')
});
const etagOf = (r: { id: string; version: number }) => `"${r.id}-v${r.version}"`;
function visibleReplies(p: Persona | null, t: Row): Reply[] {
  const handle = handles(p, t);
  return db.replies
    .filter((r) => r.thread === t.id && (!r.internal || handle))
    // A hidden or removed post: handlers see it, its author sees a placeholder, nobody else sees it.
    .filter((r) => r.status === 'visible' || handle || r.author.id === p?.id)
    .map((r) => {
      const { version: _, ...plain } = r;
      return { ...plain, body: r.status !== 'visible' && !handle ? '' : r.body, etag: etagOf(r), can: replyCan(p, t, r) };
    });
}

function out(t: Row): Thread {
  const p = me();
  const { run_short: _, reason: __, ...rest } = t;
  const o: Thread = { ...copy(rest), participant_people: t.participants.map((id) => ({ id, display_name: nameOf(id) })), reply_count: visibleReplies(p, t).length, can: can(p, t) };
  // The reported post, as it was, for the report's handlers only.
  if (t.type === 'post_report' && t.target && handles(p, t)) {
    const r = db.replies.find((x) => x.id === t.target!.id);
    const th = db.threads.find((x) => x.id === t.target!.id);
    const src = r ? { author: r.author, title: null, body: r.body, posted_at: r.created_at } : th ? { author: th.author, title: th.title, body: th.body, posted_at: th.created_at } : null;
    o.reported_post = src ? copy(src) : null;
  } else o.reported_post = null;
  return o;
}
function inf(i: StubInfraction): Infraction {
  const { version: _, ...rest } = i;
  return copy({ ...rest, user: person(people.find((x) => x.id === i.user)!.key), recorded_by: person(people.find((x) => x.id === i.recorded_by)!.key) });
}
// Who may see an infraction (pgdb, infraction_select): its User, infraction.record
// holders, and the handlers of its appeal.
const seesInfraction = (p: Persona, i: StubInfraction) =>
  i.user === p.id || p.perms.includes('infraction.record') || db.threads.some((t) => t.infraction_id === i.id && handles(p, t));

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
const event = (t: Row, action: string, detail: Record<string, unknown>, names: Record<string, string> = {}, reply_id: string | null = null) =>
  db.events.push({ id: `e-${++seq}`, thread: t.id, actor: person(me()!.key), action, detail, names, reply_id, at: new Date().toISOString() });
const nameOf = (id: string) => people.find((x) => x.id === id)?.display_name ?? `User ${id.slice(-6)}`;
const wait = () => new Promise((r) => setTimeout(r, 120));

// ---- The same calls as the live client ----

export const stubApi = {
  async me(): Promise<Person | null> {
    const p = me();
    return p ? { id: p.id, display_name: p.display_name } : null;
  },
  async caps(run?: string): Promise<Caps> {
    const p = me();
    if (!p) return noCaps();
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
    return { create, handle, suspended: false, infraction_record: p.perms.includes('infraction.record') };
  },
  async list(f: ListFilter = {}): Promise<Thread[]> {
    await wait();
    signedIn();
    const q = f.q?.trim().toLowerCase();
    return db.threads
      .filter((t) => sees(me(), t))
      .filter((t) => (!f.type || t.type === f.type) && (!f.run || t.run_short === f.run) && (!f.status || t.status === f.status) && (!f.mine || t.author.id === me()?.id))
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
    const r = n.run ? runs.find((x) => x.short === n.run || x.id === n.run) : undefined;
    if (n.run && !r) throw new Problem(404, 'No such run.');
    if (n.type !== 'grievance' && n.type !== 'staff_note' && !r) throw new Problem(422, 'A run is required for this thread type.');
    if (n.type === 'post_report' && !n.reason) throw new Problem(422, 'Reason must be abuse, copyright, privacy, or other.');
    let warnings: string[] | undefined;
    if (n.type === 'staff_note') {
      // note.create at the Run: its authors there; course and platform staff anywhere.
      const platformWide = p.learnerOf.length === 0 && p.authorOf.length === 0;
      if (!p.perms.includes('note.create') || (r ? !(p.authorOf.includes(r.short) || platformWide) : !platformWide))
        throw new Problem(403, 'You may not create a staff note at this scope.');
      const ids = [...new Set((n.audience ?? []).map((x) => x.trim().toLowerCase()))];
      if (ids.length < 1 || ids.length > MAX_AUDIENCE) throw new Problem(422, `Audience must contain 1 to ${MAX_AUDIENCE} user UUIDs.`);
      if (n.subject?.type === 'user' && ids.includes(n.subject.ref.trim().toLowerCase())) throw new Problem(422, 'The person a note is about cannot be picked as a reader.');
      if (ids.some((id) => !people.some((x) => x.id === id) && !isUuid(id))) throw new Problem(422, 'Every audience member must be a valid UUID.');
      warnings = ids.filter((id) => { const q = people.find((x) => x.id === id); return !q || !staffAt(q, r?.short ?? null); })
        .map((id) => `user ${id} holds no staff permission at this run and will not be able to read this note`);
      n = { ...n, audience: ids };
    } else if (n.audience?.length) throw new Problem(422, 'Audience is only allowed for staff notes.');
    if (n.infraction_id) {
      if (n.type !== 'grievance') throw new Problem(422, 'Only grievances can appeal an infraction.');
      const i = db.infractions.find((x) => x.id === n.infraction_id);
      if (!i || i.user !== p.id || i.status !== 'active') throw new Problem(422, 'The infraction is not there, or it is not yours to appeal.');
      if (db.threads.some((t) => t.infraction_id === i.id && isLive(t))) throw new Problem(409, 'This infraction already has an open appeal.');
    }
    const stamp = new Date().toISOString();
    const t = row({
      ref,
      type: n.type,
      title: n.title,
      body: n.body,
      author: { id: p.id, display_name: p.display_name },
      ...(r ? inRun(r.short) : {}),
      subject: n.subject ?? null,
      audience: (n.audience ?? []).map((id) => ({ id, display_name: nameOf(id) })),
      reason: n.reason ?? null,
      infraction_id: n.infraction_id ?? null,
      target: n.target ? { ...n.target, excerpt: null } : null,
      created_at: stamp,
      last_activity_at: stamp,
      ...(n.type === 'grievance' ? { ack_due_at: new Date(Date.now() + 24 * H).toISOString(), due_at: new Date(Date.now() + 15 * 24 * H).toISOString() } : {})
    });
    db.threads.push(t);
    event(t, 'create', { type: t.type });
    return { ...out(t), ...(warnings?.length ? { warnings } : {}) };
  },
  async reply(ref: string, body: string, internal = false): Promise<Reply> {
    const p = signedIn();
    const t = find(ref);
    const c = can(p, t);
    if (!c.reply) throw new Problem(409, 'This thread is closed to replies.');
    if (internal && !c.handle) throw new Problem(403, 'Only handlers write internal replies.');
    if (internal && t.type === 'staff_note') throw new Problem(422, 'Internal replies are not allowed on staff notes.');
    const r: StubReply = { id: `r-${++seq}`, thread: t.id, author: { id: p.id, display_name: p.display_name }, body, internal, status: 'visible', edited_at: null, created_at: new Date().toISOString(), version: 1 };
    db.replies.push(r);
    t.last_activity_at = r.created_at;
    const { version: _, ...plain } = r;
    return { ...copy(plain), etag: etagOf(r), can: replyCan(p, t, r) };
  },
  async edit(ref: string, patch: { title?: string; body?: string }): Promise<Thread> {
    const t = find(ref);
    if (!can(me(), t).edit) throw new Problem(403, 'Only the author edits an open discussion or note.');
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
    const from = t.assignee?.id ?? null;
    t.assignee = p ? { id: p.id, display_name: p.display_name } : null;
    event(t, 'assign', { from, to: p?.id ?? null }, Object.fromEntries([from, p?.id].filter(Boolean).map((id) => [id!, nameOf(id!)])));
    return out(t);
  },
  async replyStatus(r0: Pick<Reply, 'id' | 'etag'>, status: Reply['status']): Promise<void> {
    await wait();
    const r = db.replies.find((x) => x.id === r0.id);
    const t = r && db.threads.find((x) => x.id === r.thread);
    if (!r || !t || !replyCan(me(), t, r).moderate) throw new Problem(403, 'Only moderators hide or remove a post.');
    if (r0.etag !== etagOf(r)) throw new Problem(412, 'Someone changed this meanwhile. It was loaded again: check and try once more.');
    if (r.status === 'removed') throw new Problem(409, 'A removed reply stays removed.');
    const from = r.status;
    r.status = status;
    r.version++;
    event(t, 'reply_status', { from, to: status }, {}, r.id);
  },
  async editReply(r0: Pick<Reply, 'id' | 'etag'>, body: string): Promise<void> {
    await wait();
    const r = db.replies.find((x) => x.id === r0.id);
    const t = r && db.threads.find((x) => x.id === r.thread);
    if (!r || !t || !replyCan(me(), t, r).edit) throw new Problem(403, 'Only its author edits a reply, within 5 minutes.');
    if (r0.etag !== etagOf(r)) throw new Problem(412, 'Someone changed this meanwhile. It was loaded again: check and try once more.');
    if (!body.trim()) throw new Problem(422, 'Body must have 1 to 10000 characters.');
    Object.assign(r, { body: body.trim(), edited_at: new Date().toISOString(), version: r.version + 1 });
  },

  // ---- Invited people ----
  async setParticipants(ref: string, users: string[]): Promise<Thread> {
    await wait();
    const t = find(ref);
    if (!handles(me(), t)) throw new Problem(403, 'Only a handler may invite people.');
    if (!assignable(t)) throw new Problem(422, 'Discussions and internal notes take no invited people.');
    const ids = [...new Set(users.map((u) => u.trim().toLowerCase()))];
    if (ids.length > MAX_PARTICIPANTS) throw new Problem(422, `At most ${MAX_PARTICIPANTS} people can be invited.`);
    const about = out(t).reported_post?.author.id;
    if (about && ids.includes(about)) throw new Problem(403, 'The person a report is about cannot be invited to it.');
    const from = [...t.participants];
    t.participants = ids;
    event(t, 'participants', { from, to: ids }, Object.fromEntries([...from, ...ids].map((id) => [id, nameOf(id)])));
    return out(t);
  },

  // ---- Files ----
  async attachments(ref: string): Promise<Attachment[]> {
    const t = find(ref);
    const p = me();
    const visible = new Set(visibleReplies(p, t).map((r) => r.id));
    return db.files
      .filter((f) => f.thread === t.id && (!f.reply_id || visible.has(f.reply_id)))
      .map(({ thread: _, url: __, ...f }) => copy(f));
  },
  async attach(ref: string, file: File, replyId?: string): Promise<Attachment> {
    await wait();
    const p = signedIn();
    const t = find(ref);
    const why = fileProblem(file);
    if (why) throw new Problem(422, why);
    if (t.status !== 'open' && t.status !== 'in_progress') throw new Problem(409, 'Files can only be added while the thread is open.');
    if (replyId) {
      const r = db.replies.find((x) => x.id === replyId);
      if (!r || r.thread !== t.id || r.author.id !== p.id) throw new Problem(403, 'Only the reply author may attach files to the reply.');
      if (r.status !== 'visible') throw new Problem(409, 'Files cannot be added to a hidden or removed reply.');
    } else if (t.author.id !== p.id) throw new Problem(403, 'Only the thread author may attach files to the thread.');
    const f: StubFile = { id: `f-${++seq}`, thread: t.id, reply_id: replyId ?? null, uploaded_by: p.id, name: file.name, content_type: file.type, size_bytes: file.size, scan_status: 'pending', created_at: new Date().toISOString(), url: URL.createObjectURL(file) };
    db.files.push(f);
    // The stub's scanner: clean after a moment ("blocked" for a name with "virus" in it).
    setTimeout(() => {
      const g = db.files.find((x) => x.id === f.id);
      if (g) g.scan_status = /virus/i.test(g.name) ? 'blocked' : 'clean';
    }, 1500);
    const { thread: _, url: __, ...view } = f;
    return copy(view);
  },
  async download(id: string): Promise<string> {
    const f = db.files.find((x) => x.id === id);
    if (!f) throw new Problem(404, 'Not found.');
    find(f.thread);
    if (f.scan_status === 'pending') throw new Problem(409, 'This attachment is still being scanned.');
    if (f.scan_status === 'blocked') throw new Problem(403, 'This attachment was blocked by scanning.');
    return f.url;
  },

  // ---- Infractions ----
  async infractions(f: { user?: string; run?: string; status?: string } = {}): Promise<Infraction[]> {
    await wait();
    const p = signedIn();
    return db.infractions
      .filter((i) => seesInfraction(p, i) && (!f.user || i.user === f.user) && (!f.status || i.status === f.status) && (!f.run || i.run_id === f.run || runs.find((r) => r.short === f.run)?.id === i.run_id))
      .sort((a, b) => b.created_at.localeCompare(a.created_at))
      .map(inf);
  },
  async infraction(id: string): Promise<Infraction> {
    const p = signedIn();
    const i = db.infractions.find((x) => x.id === id || x.ref === id);
    if (!i || !seesInfraction(p, i)) throw new Problem(404, 'Not found. The thread does not exist, or you may not see it.');
    return inf(i);
  },
  async recordInfraction(n: NewInfraction): Promise<Infraction> {
    await wait();
    const p = signedIn();
    if (!p.perms.includes('infraction.record')) throw new Problem(403, 'You may not record an infraction at this scope.');
    if (n.user_id === p.id) throw new Problem(422, 'You cannot record an infraction against yourself.');
    if (!n.body.trim()) throw new Problem(422, 'Body must have 1 to 10000 characters.');
    let run_id: string | null = null;
    if (n.report_id) {
      const rpt = db.threads.find((t) => t.id === n.report_id && t.type === 'post_report');
      if (!rpt) throw new Problem(422, 'Report must be a post report.');
      if (rpt.author.id === p.id) throw new Problem(403, 'The person who filed a report cannot record an infraction from it.');
      const target = out(rpt).reported_post;
      if (!target || target.author.id !== n.user_id) throw new Problem(422, 'The reported post, the infraction or the report is not there.');
      run_id = rpt.run?.id ?? null;
    }
    const i: StubInfraction = { id: `i-${++seq}`, ref: `INF-2026-${String(db.infractions.length + 1).padStart(6, '0')}`, user: n.user_id, run_id, report_id: n.report_id ?? null, reason: n.reason, body: n.body.trim(), recorded_by: p.id, status: 'active', overturned_at: null, created_at: new Date().toISOString(), version: 1 };
    db.infractions.push(i);
    return inf(i);
  },
  async overturn(id: string): Promise<Infraction> {
    await wait();
    const p = signedIn();
    const i = db.infractions.find((x) => x.id === id || x.ref === id);
    if (!i || !seesInfraction(p, i)) throw new Problem(404, 'Not found.');
    if (i.status === 'overturned') throw new Problem(409, 'This infraction is already overturned.');
    if (i.recorded_by === p.id) throw new Problem(403, 'The person who recorded an infraction cannot overturn it.');
    if (!db.threads.some((t) => t.infraction_id === i.id && isLive(t) && handles(p, t))) throw new Problem(404, 'Not found.');
    Object.assign(i, { status: 'overturned', overturned_at: new Date().toISOString(), version: i.version + 1 });
    return inf(i);
  },

  // ---- People, for a note's readers ----
  async runPeople(run: string): Promise<Person[]> {
    const r = runs.find((x) => x.short === run || x.id === run);
    if (!r) throw new Problem(404, 'No such run.');
    const p = signedIn();
    return people.filter((x) => x.id !== p.id && (x.learnerOf.includes(r.short) || x.authorOf.includes(r.short))).map((x) => ({ id: x.id, display_name: x.display_name }));
  },
  async findByEmail(email: string): Promise<Person> {
    const p = signedIn();
    if (!p.perms.includes('user.read')) throw new Problem(403, 'You may not look people up by email. Pick them from the list, or paste their user id.');
    const q = people.find((x) => `${x.key}@example.ac.in` === email.trim().toLowerCase());
    if (!q) throw new Problem(404, 'Nobody has that email address.');
    return { id: q.id, display_name: q.display_name };
  },
  async person(id: string): Promise<Person> {
    const k = id.trim().toLowerCase();
    return { id: k, display_name: nameOf(k) };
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
