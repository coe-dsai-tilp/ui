// In-memory stand-in for the API. Each action names the call it stands for.
import * as d from './data.ts';
import type { Run, RunStatus } from '#lib/api/schema.ts';
import type { DateChange, EnrolmentNext, NoticeNext, UserNext } from '#lib/api/pending.ts';

const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v));

// said counts each say(), so the same message said again is shown (and announced) again.
export const ui = $state({ persona: 'visitor', message: '', said: 0 });
export const db = $state({
  runs: clone(d.runs),
  courses: clone(d.courses),
  users: clone(d.users),
  enrolments: clone(d.enrolments),
  grants: clone(d.grants),
  notices: clone(d.notices),
  // run.meta.date_history and the last rejection, kept per Run id in the stub.
  dateHistory: {} as Record<string, DateChange[]>,
  rejections: {} as Record<string, { reason: string; by: string; at: string }>,
  // Build jobs, each tied to its Run, so one Run never shows another's (audit U41).
  jobs: d.runs.filter((r) => r.current_rev).map((r) => ({ id: `job-${r.code}`, run: r.id, kind: 'revision.build', status: 'succeeded', warnings: 'WCAG: one image has no alt text' })) as { id: string; run: string; kind: string; status: 'queued' | 'succeeded' | 'failed'; warnings: string; trace?: string }[],
  audit: [] as { id: string; occurred_at: string; action: string; actor: string | null; object: string | null; detail: Record<string, unknown> }[],
  // The consent ledger per User, so it survives moving between pages (api.md 5.1).
  consents: clone(d.consents),
  // Revisions per Run id, newest first (api.md 5.5, audit U41).
  revisions: clone(d.revisions),
  itemSchedules: {} as Record<string, Record<string, { starts_at: string | null; ends_at: string | null }>>,
  itemScheduleHistory: {} as Record<string, { rev: number; item: string; field: 'starts_at' | 'ends_at'; old: string | null; new: string | null; at: string }[]>,
  progress: {
    'enr-1': { 'a3f-0b4-01': 'done', 'a3f-0b4-02': 'in_progress' },
    'enr-2': Object.fromEntries(d.items('0b2').filter(i => !i.flags.hidden).map(i => [i.item_id, 'done']))
  } as Record<string, Record<string, string>>
});

// Compare times as instants, not as text (api.md section 1: every time carries an offset).
export const time = (s: string) => new Date(s).getTime();
// An ISO 8601 date and time with an offset. Input without one is a 422 (api.md section 1).
// An ISO 8601 date and time with an offset (api.md section 1). The day must exist in its month
// and the time must be in range, because Date rolls 2027-02-30 over to 2 March (audit K3).
export function withOffset(s: string) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?(?:([+-])(\d{2}):(\d{2})|Z)$/.exec(s);
  if (!m) return false;
  const [y, mo, day, h, mi, sec = '0', , oh = '0', om = '0'] = m.slice(1) as string[];
  const days = new Date(Date.UTC(+y, +mo, 0)).getUTCDate();
  // Offsets run from -14:00 to +14:00, so +14:59 or -14:30 is refused.
  return +mo >= 1 && +mo <= 12 && +day >= 1 && +day <= days && +h <= 23 && +mi <= 59 && +sec <= 59 && +om <= 59 && +oh * 60 + +om <= 14 * 60 && !Number.isNaN(time(s));
}

export const say = (m: string) => {
  ui.message = m;
  ui.said++;
};
export const me = (): UserNext | undefined => db.users[ui.persona];
export const active = () => me()?.status === 'active';

// A Notice for one User, written by the call that causes it (api.md section 3).
export function notify(userId: string, kind: NoticeNext['kind'], text: string, link: string | null = null) {
  db.notices[userId] ??= [];
  db.notices[userId].unshift({ id: `n${Date.now()}${Math.random()}`, kind, text, created_at: d.now, read_at: null, link });
}
export function audit(action: string, object: string | null, detail: Record<string, unknown> = {}) {
  db.audit.unshift({ id: `a${db.audit.length + 1}`, occurred_at: d.now, action, actor: me()?.id ?? null, object, detail });
}

// Links out to the forum service (docs/forum/ui.md, "Links from the platform UI").
export const forum = {
  discussion: (r: Run) => `${d.FORUM}/runs/${r.short}/discussions`,
  problem: (r: Run, item: string) => `${d.FORUM}/report-problem?run=${r.short}&item=${item}`,
  grievance: `${d.FORUM}/grievances/new`,
  // The handler work queue (docs/forum/ui.md, For handlers).
  queue: `${d.FORUM}/queue`,
  thread: (ref: string) => `${d.FORUM}/threads/${ref}`
};

// Default role permissions, data-model.md "Role".
const author = ['run.create', 'run.write', 'repo.read', 'revision.append', 'qb.write', 'run.submit', 'course.update'];
const moderator = [...author, 'run.approve', 'run.reject', 'role.grant:author', 'role.grant:learner', 'role.read'];
const perms: Record<string, string[]> = {
  // A run's creator holds author and course_moderator by default, so self-approval is the default.
  author: moderator,
  moderator,
  org_admin: [...moderator, 'course.create', 'run.takedown', 'run.restore', 'org.update', 'user.read'],
  platform_admin: ['setting.update', 'role.update', 'run.takedown', 'run.restore', 'user.suspend', 'user.correct_identity', 'user.read', 'role.read'],
  privacy_officer: ['consent.read', 'erasure.process', 'incident.manage', 'user.read', 'audit.read'],
  log_auditor: ['audit.read'],
  forum_moderator: ['post.moderate', 'report.handle']
};
// A suspended User holds no permissions, but may still file grievances (decided 2026-12-17).
export const can = (p: string) => active() && (perms[ui.persona] ?? []).includes(p);
export const isStaff = () => can('run.write') || can('run.takedown');


export const hidden = (r: Run) => ['draft', 'submitted', 'suspended'].includes(r.status);
export const canSeeRun = (r: Run) => !hidden(r) || can('run.write') || can('run.approve') || can('run.takedown');
// Flow 3, row 2: run.write and run.approve holders read every item, hidden ones too (audit U22).
export const canPreviewItems = () => can('run.write') || can('run.approve');
export const previews = canPreviewItems;
export const visibleRuns = () => db.runs.filter(canSeeRun);
export const current = (r: Run) => ['scheduled', 'enrolling', 'running'].includes(r.status);
export const courseOf = (r: Run) => db.courses.find((c) => c.id === r.course.id)!;
export const findRun = (id: string) => db.runs.find((r) => r.id === id);
export const enrolmentFor = (runId: string) => db.enrolments.find((e) => e.user.id === ui.persona && e.run.id === runId);
const liveEnrolment = (e: EnrolmentNext | undefined) => !!e && ['enrolled', 'completed', 'certified'].includes(e.status);
export const isEnrolled = (runId: string) => liveEnrolment(enrolmentFor(runId));
const learnerGrant = (user: string, run: Run) => db.grants.find(g => g.user.id === user && g.role === 'learner' && g.scope === `run ${run.short}` && g.valid_to === null);
const hasEnrolledRead = (run: Run) => active() && isEnrolled(run.id) && !!me() && !!learnerGrant(me()!.id, run);
const started = (item: d.Item) => !item.starts_at || Date.parse(item.starts_at) <= Date.parse(d.now);
export function runItems(run: Run): d.Item[] {
  return d.items(run.code).map(item => ({ ...item, ...db.itemSchedules[run.id]?.[item.item_id] }));
}
// Schedule changes belong to the append-only revision, rather than rewriting another Run's items.
export function recordItemSchedule(run: Run, next: Record<string, { starts_at: string | null; ends_at: string | null }>) {
  const prior = runItems(run);
  db.itemSchedules[run.id] ??= {};
  db.itemScheduleHistory[run.id] ??= [];
  for (const item of prior) {
    const change = next[item.item_id];
    if (!change) continue;
    for (const field of ['starts_at', 'ends_at'] as const) {
      if ((item[field] ?? null) !== change[field]) db.itemScheduleHistory[run.id].unshift({ rev: run.current_rev!, item: item.item_id, field, old: item[field] ?? null, new: change[field], at: d.now });
    }
    db.itemSchedules[run.id][item.item_id] = change;
  }
}
export const progressState = (e: EnrolmentNext, item: string) => db.progress[e.id]?.[item] ?? 'not_started';

// POST /users/lookup (api.md 5.1). Unseen or unknown ids are left out.
// display_name is always given; name (legal) only with user.read.
export function lookupUsers(ids: string[]): { items: { id: string; display_name: string; name: string | null }[] } {
  const seen = (id: string) => can('user.read') || (can('role.read') && db.grants.some((g) => g.user.id === id));
  return {
    items: [...new Set(ids)].flatMap((id) => {
      const u = db.users[id];
      return u && seen(id) ? [{ id, display_name: u.display_name, name: can('user.read') && u.onboarding.finished ? u.legal_name : null }] : [];
    })
  };
}
export const names = (ids: string[]) =>
  new Map(lookupUsers(ids).items.map((u) => [u.id, u.name ? `${u.display_name} (${u.name})` : u.display_name]));

// Flow 3: ordered read decision table. Staff preview is distinct from learner rights.
export function readable(run: Run, item: d.Item): { ok: boolean; why: string } {
  if (!canSeeRun(run)) return { ok: false, why: '404 not found' };
  if (me() && !active()) return { ok: false, why: '403 user-suspended' };
  if (canPreviewItems()) return { ok: true, why: item.flags.hidden ? 'staff preview of a hidden item' : 'staff preview' };
  if (item.flags.hidden) return { ok: false, why: '404 not found' };
  if (item.flags.teaser) return { ok: true, why: 'teaser' };
  if (hasEnrolledRead(run)) return started(item) ? { ok: true, why: 'gated' } : { ok: false, why: `Available from ${item.starts_at}` };
  const inMode = run.access_mode === 'open' || (run.access_mode === 'preview' && item.flags.preview);
  if (inMode && run.access_audience === 'all') return { ok: true, why: 'public copy' };
  if (inMode && run.access_audience === 'run_auditor') {
    if (!me()) return { ok: false, why: 'Sign in to read' };
    if (active() && me()?.onboarding.finished) return started(item) ? { ok: true, why: 'gated' } : { ok: false, why: `Available from ${item.starts_at}` };
  }
  return { ok: false, why: 'Enrol to read' };
}

export function enrolProblem(run: Run): string | null {
  const u = me();
  if (!canSeeRun(run) || hidden(run)) return '404 not found';
  if (!u) return '401 unauthenticated. Sign in first.';
  if (!active()) return '403 user-suspended';
  if (!u.onboarding.finished) return '403 onboarding-required';
  const now = Date.parse(d.now);
  if (!['scheduled', 'enrolling', 'running'].includes(run.status) || !run.current_rev ||
      !run.enrol_opens_at || !run.enrol_closes_at ||
      !(Date.parse(run.enrol_opens_at) <= now && now < Date.parse(run.enrol_closes_at))) return '409 enrolment-closed';
  if (isEnrolled(run.id)) return '409 already-enrolled';
  const taken = db.enrolments.filter(e => e.run.id === run.id && liveEnrolment(e)).length;
  if (run.capacity !== null && taken >= run.capacity) return '409 run-full. Try another current Run of this course.';
  return null;
}
export function enrol(run: Run): boolean {
  const problem = enrolProblem(run);
  if (problem) { say(problem); return false; }
  const u = me()!;
  const old = enrolmentFor(run.id);
  const total = runItems(run).filter(i => !i.flags.hidden).length;
  const e = old ?? { id: `enr-${db.enrolments.length + 1}`, user: { id: u.id }, run: { id: run.id, short: run.short, name: run.name }, status: 'enrolled', enrolled_at: d.now, joined_rev: run.current_rev!, source: 'self', progress_summary: { done: 0, in_progress: 0, total }, created_at: d.now, updated_at: d.now } as EnrolmentNext;
  if (old) Object.assign(old, { status: 'enrolled', enrolled_at: d.now, joined_rev: run.current_rev!, source: 'self', updated_at: d.now });
  else db.enrolments.push(e);
  const existing = learnerGrant(u.id, run);
  if (existing) { existing.valid_to = d.now; audit('role.revoke', existing.id, { user: u.id, run: run.id }); }
  const grant = { id: `g${db.grants.length + 1}`, user: { id: u.id }, role: 'learner', scope: `run ${run.short}`, valid_from: d.now, valid_to: null };
  db.grants.push(grant);
  audit(old ? 'enrolment.reactivate' : 'enrolment.create', e.id, { user: u.id, run: run.id, source: 'self', joined_rev: e.joined_rev });
  audit('role.grant', grant.id, { user: u.id, role: 'learner', run: run.id });
  say(`${old ? '200 reactivated' : '201 enrolled'}.${u.is_minor ? ' Prototype: the real system tells your guardian by email.' : ''}`);
  return true;
}

export function withdrawEnrolment(e: EnrolmentNext): boolean {
  const run = findRun(e.run.id);
  if (!active() || me()?.id !== e.user.id || !run || !liveEnrolment(e)) { say('403 forbidden or invalid enrolment.'); return false; }
  const grant = learnerGrant(e.user.id, run);
  e.status = 'withdrawn';
  e.updated_at = d.now;
  if (grant) { grant.valid_to = d.now; audit('role.revoke', grant.id, { user: e.user.id, run: run.id, role: 'learner' }); }
  audit('enrolment.withdraw', e.id, { user: e.user.id, run: run.id });
  say('Withdrawn. The learner grant has ended. Progress is kept.');
  return true;
}
export function canWriteProgress(run: Run, item: d.Item) {
  return canSeeRun(run) && !hidden(run) && hasEnrolledRead(run) && !item.flags.hidden && started(item);
}
function progressSummary(e: EnrolmentNext, run: Run) {
  const list = runItems(run).filter(i => !i.flags.hidden);
  e.progress_summary = { done: list.filter(i => progressState(e, i.item_id) === 'done').length, in_progress: list.filter(i => progressState(e, i.item_id) === 'in_progress').length, total: list.length };
  e.updated_at = d.now;
}
function finish(e: EnrolmentNext) {
  if (e.status === 'enrolled') { e.status = 'completed'; audit('enrolment.complete', e.id, { run: e.run.id, user: e.user.id }); }
}
export function markProgress(run: Run, item: d.Item, state: 'in_progress' | 'done') {
  const e = enrolmentFor(run.id);
  if (!e || !canWriteProgress(run, item)) return say('403 progress unavailable.');
  if (progressState(e, item.item_id) === 'done' && state !== 'done') return say('Progress remains done.');
  db.progress[e.id] ??= {};
  db.progress[e.id][item.item_id] = state;
  progressSummary(e, run);
  if (e.progress_summary.total > 0 && e.progress_summary.done === e.progress_summary.total) finish(e);
  say(`Progress saved: ${state}.`);
}
export function completeEnrolment(e: EnrolmentNext, markAll: boolean) {
  const run = findRun(e.run.id);
  if (!run || hidden(run) || !hasEnrolledRead(run) || e.user.id !== me()?.id || e.status !== 'enrolled') return say('409 invalid-transition or progress unavailable.');
  if (markAll) {
    db.progress[e.id] ??= {};
    for (const item of runItems(run).filter(i => !i.flags.hidden)) db.progress[e.id][item.item_id] = 'done';
  }
  progressSummary(e, run);
  finish(e);
  say('200 marked complete. It stays completed even if items are added later.');
}

export function toggleUserSuspension(userId: string, reason: string): boolean {
  const user = db.users[userId];
  if (!can('user.suspend') || !user) { say('403 forbidden.'); return false; }
  if (!reason.trim()) { say('422 validation: a reason is required.'); return false; }
  if (user.status !== 'active' && user.status !== 'suspended') { say('409 invalid-transition.'); return false; }
  const from = user.status;
  user.status = from === 'active' ? 'suspended' : 'active';
  user.updated_at = d.now;
  audit(user.status === 'suspended' ? 'user.suspend' : 'user.unsuspend', user.id, { from, to: user.status, reason: reason.trim() });
  notify(user.id, 'account', `Your account is ${user.status === 'suspended' ? 'suspended' : 'restored'}. Reason: ${reason.trim()}`);
  say(`200 user is ${user.status}.`);
  return true;
}

// The status the dates imply at a time t (api.md 5.4, Run states).
export function implied(r: Run, t = d.now): RunStatus {
  if (r.ends_at && time(t) >= time(r.ends_at)) return 'closed';
  if (r.starts_at && time(t) >= time(r.starts_at)) return 'running';
  if (r.enrol_opens_at && time(t) >= time(r.enrol_opens_at)) return 'enrolling';
  return 'scheduled';
}

// POST /runs/{run}/{submit|approve|reject|archive|suspend|restore} (api.md 5.4, Run states)
const moves: Record<string, [RunStatus[], string]> = {
  submit: [['draft'], 'run.submit'],
  approve: [['draft', 'submitted'], 'run.approve'],
  reject: [['submitted'], 'run.reject'],
  archive: [['closed'], 'run.write'],
  suspend: [['submitted', 'scheduled', 'enrolling', 'running', 'closed', 'archived'], 'run.takedown'],
  restore: [['suspended'], 'run.restore']
};
export const actions = Object.keys(moves);
export const allowed = (run: Run, a: string) => moves[a][0].includes(run.status) && can(moves[a][1]);
// Stub: the author personas hold author on every Run.
const authorsOf = (_run: Run) => ['author', 'moderator'];
// Every learner who still holds the learner grant: enrolled, completed or certified (scenario 12 step 6, audit K4).
const learnersOf = (run: Run) => db.enrolments.filter((e) => e.run.id === run.id && liveEnrolment(e)).map((e) => e.user.id);

export function act(run: Run, a: string, reason = '') {
  if (!allowed(run, a)) return say('409 invalid-transition.');
  if (['reject', 'suspend', 'restore'].includes(a) && !reason.trim()) return say('422 validation: a reason is required.');
  if (a === 'approve') {
    const missing = [!run.current_rev && 'current_rev', !run.starts_at && 'starts_at', !run.enrol_opens_at && 'enrol_opens_at', !run.enrol_closes_at && 'enrol_closes_at'].filter(Boolean);
    if (missing.length) return say(`409 invalid-transition. Missing: ${missing.join(', ')}.`);
  }
  const from = run.status;
  if (a === 'suspend') run.meta = { ...run.meta, suspended_from: run.status };
  run.status =
    a === 'submit' ? 'submitted'
    : a === 'approve' ? implied(run)
    : a === 'reject' ? 'draft'
    : a === 'archive' ? 'archived'
    : a === 'suspend' ? 'suspended'
    : (() => { const kept = (run.meta?.suspended_from as RunStatus) ?? 'running'; return ['scheduled', 'enrolling', 'running'].includes(kept) ? implied(run) : kept; })();
  audit(`run.${a}`, `run ${run.short}`, { from, to: run.status, ...(reason ? { reason } : {}) });
  if (a === 'reject') {
    // Notice to each author with the reason, and a staff note in the forum (api.md section 3, Rejection).
    db.rejections[run.id] = { reason, by: me()?.display_name ?? '', at: d.now };
    // The Notice links to the staff_note thread the forum creates (api.md section 3, Rejection, step 3).
    const ref = `note-${run.short}-${db.audit.length}`;
    authorsOf(run).forEach((id) => notify(id, 'run', `"${run.name}" was sent back to draft. Reason: ${reason}`, forum.thread(ref)));
  }
  if (a === 'suspend' || a === 'restore') learnersOf(run).forEach((id) => notify(id, 'run', `"${run.name}" was ${a === 'suspend' ? 'paused' : 'restored'}.`));
  say(`200 ${a}: ${run.name} is now ${run.status}.`);
}

// PATCH /runs/{run}: a date change moves the status and is kept in meta.date_history (api.md 5.4).
export function saveDates(run: Run, next: Partial<Record<'starts_at' | 'ends_at' | 'enrol_opens_at' | 'enrol_closes_at', string | null>>) {
  db.dateHistory[run.id] ??= [];
  const log = db.dateHistory[run.id];
  for (const [k, v] of Object.entries(next) as [keyof typeof next, string | null][]) {
    if ((run[k] ?? null) === v) continue;
    log.unshift({ field: k, old: run[k] ?? null, new: v, by: me()?.display_name ?? '', at: d.now });
    run[k] = v;
  }
  if (['scheduled', 'enrolling', 'running', 'closed'].includes(run.status)) {
    const to = implied(run);
    if (to !== run.status) {
      audit('run.move', `run ${run.short}`, { from: run.status, to });
      run.status = to;
    }
  }
}

// A failed Job rolls back, leaves job.fail with a trace, and sends an incident Notice (api.md section 3).
export function failJob(run: Run, kind: string, trace: string) {
  db.jobs.unshift({ id: `job-${run.code}-${db.jobs.length + 1}`, run: run.id, kind, status: 'failed', warnings: '', trace });
  audit('job.fail', `run ${run.short}`, { kind, trace });
  notify(ui.persona, 'incident', `The ${kind} job for "${run.name}" failed and was rolled back. You can try again.`);
}

// POST /users/me/consents. The ledger is append-only and kept per User (api.md 5.1).
export function recordConsent(purpose: 'platform_use' | 'marketing', action: 'grant' | 'withdraw') {
  const u = me();
  if (!u) return;
  db.consents[u.id] ??= [];
  const list = db.consents[u.id];
  list.push(d.consent(`${u.id}-c${list.length + 1}`, purpose, action, d.now));
  audit(`consent.${action}`, `user ${u.id}`, { purpose });
}

// POST /users/{id}/identity-correction. Needs user.correct_identity. Old and new values are audited (api.md 5.1).
export function correctIdentity(u: UserNext, name: string, reason: string) {
  if (!can('user.correct_identity')) return say('403 forbidden: you lack user.correct_identity.');
  if (!reason.trim() || !name.trim()) return say('422 validation: a new name and a reason are required.');
  audit('user.identity_correct', `user ${u.id}`, { field: 'legal_name', old: u.legal_name, new: name.trim(), reason });
  u.legal_name = name.trim();
  // The User gets a Notice of kind account (api.md 5.1, identity correction).
  notify(u.id, 'account', `Your legal name was corrected to ${u.legal_name}. Reason: ${reason}.`);
  say('200 corrected. The old and new values are in the audit log, and the user is notified.');
}

// POST /role-grants. Needs role.grant:<role> (api.md 5.3). learner is granted at Run scope only;
// its Enrolment is created or reactivated with source admin, outside the window and capacity (api.md flow 4).
export function grantRole(userId: string, role: string, scope: string) {
  if (!can(`role.grant:${role}`)) return say(`403 forbidden: you lack role.grant:${role}.`);
  if (role === 'learner') {
    const run = db.runs.find((r) => scope === `run ${r.short}`);
    if (!run) return say('422 validation: learner is granted at Run scope only.');
    // The admin path skips only the window and capacity. The User checks of flow 4 step 1 still hold (assumed).
    const target = db.users[userId];
    if (target?.status !== 'active') return say('403 user-suspended: the user is not active.');
    if (!target.onboarding.finished) return say('403 onboarding-required: the user has not finished on-boarding.');
    if (hidden(run) || !run.current_rev) return say('409 enrolment-closed. The Run must be published.');
    const old = db.enrolments.find((e) => e.user.id === userId && e.run.id === run.id);
    // An active Enrolment gives 409; a withdrawn or removed one is reactivated (api.md flow 4).
    if (old && !['withdrawn', 'removed'].includes(old.status)) return say('409 already-enrolled.');
    if (old) {
      // Reactivation keeps the row and its progress, and sets enrolled_at, joined_rev and source (api.md flow 4, audit U40).
      Object.assign(old, { status: 'enrolled', enrolled_at: d.now, joined_rev: run.current_rev ?? 1, source: 'admin', updated_at: d.now });
      audit('enrolment.reactivate', `run ${run.short}`, { enrolment: old.id, source: 'admin' });
    } else {
      const id = `enr-${db.enrolments.length + 1}`;
      const total = runItems(run).filter((i) => !i.flags.hidden).length;
      db.enrolments.push({ id, user: { id: userId }, run: { id: run.id, short: run.short, name: run.name }, status: 'enrolled', enrolled_at: d.now, joined_rev: run.current_rev ?? 1, source: 'admin', progress_summary: { done: 0, in_progress: 0, total }, created_at: d.now, updated_at: d.now } as EnrolmentNext);
      audit('enrolment.create', `run ${run.short}`, { enrolment: id, source: 'admin' });
    }
  }
  db.grants.push({ id: `g${db.grants.length + 1}`, user: { id: userId }, role, scope, valid_from: d.now, valid_to: null });
  audit('role.grant', scope, { role, user: userId });
  say(role === 'learner' ? '201 granted. The learner is enrolled in the run.' : '201 granted.');
}

// POST /role-grants/{id}/end. Needs role.grant:<role> and a reason. A grant is ended, never deleted.
// Ending a learner grant removes the Enrolment it made.
export function endGrant(id: string, reason: string) {
  const g = db.grants.find((x) => x.id === id);
  if (!g) return;
  if (!can(`role.grant:${g.role}`)) return say(`403 forbidden: you lack role.grant:${g.role}.`);
  if (!reason.trim()) return say('422 validation: a reason is required.');
  g.valid_to = d.now;
  audit('role.revoke', g.scope, { role: g.role, user: g.user.id, reason });
  if (g.role === 'learner') {
    const e = db.enrolments.find((x) => x.user.id === g.user.id && `run ${x.run.short}` === g.scope && liveEnrolment(x));
    if (e) {
      e.status = 'removed';
      e.updated_at = d.now;
      audit('enrolment.remove', g.scope, { enrolment: e.id });
    }
  }
  say('200 grant ended. It is not deleted.');
}
