// The forum's objects, as docs/forum/api.md (commons) describes them.
// The live client (live.ts) turns the service's answers into these shapes.

export type ThreadType = 'discussion' | 'post_report' | 'content_report' | 'grievance' | 'staff_note';
export type Person = { id: string; display_name: string };
export type RunRef = { id: string; short?: string; name?: string };

export type Can = { reply: boolean; edit: boolean; withdraw: boolean; handle: boolean };
export type ReplyCan = { edit: boolean; moderate: boolean };

export type Thread = {
  id: string;
  ref: string;
  type: ThreadType;
  run: RunRef | null;
  subject: { type: string; ref: string } | null;
  target: { kind: 'thread' | 'reply'; id: string; excerpt?: string | null } | null;
  // A note's readers (pgdb: 1 to 50 users). Empty for every other type.
  audience: Person[];
  author: Person;
  // Invited people (pgdb: thread.participants, at most 10), as ids and with names.
  participants: string[];
  participant_people: Person[];
  title: string;
  body: string;
  status: string;
  assignee: Person | null;
  ack_due_at: string | null;
  due_at: string | null;
  acknowledged_at: string | null;
  resolution: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  edited_at: string | null;
  reply_count: number | null;
  last_activity_at: string;
  created_at: string;
  can: Can;
  // A post report: the reported post as it was, for its handlers only.
  reported_post?: { author: Person; title: string | null; body: string; posted_at: string | null } | null;
  // A grievance that appeals an infraction.
  infraction_id?: string | null;
  // POST /threads on a note: readers who hold no staff permission at the Run.
  warnings?: string[];
};

export type Reply = {
  id: string;
  thread: string;
  author: Person;
  body: string;
  internal: boolean;
  status: 'visible' | 'hidden' | 'removed';
  edited_at: string | null;
  created_at: string;
  // Per reply, from the service: its version for If-Match, and what the caller may do.
  etag?: string | null;
  can?: ReplyCan;
};

// names: a name for each user id in detail (assignee, participants).
export type ForumEvent = { id: string; actor: Person | null; action: string; detail: Record<string, unknown>; names: Record<string, string>; reply_id?: string | null; at: string };

// GET /me/capabilities: what the caller may create and handle. For the buttons only.
export type Caps = { create: string[]; handle: string[]; suspended: boolean; infraction_record: boolean };
export const noCaps = (): Caps => ({ create: [], handle: [], suspended: false, infraction_record: false });

// An infraction: a warning on record against a User (pgdb, infraction). Its User
// may appeal it with a grievance; a handler of that appeal may overturn it.
export type Reason = 'abuse' | 'copyright' | 'privacy' | 'other';
export type Infraction = {
  id: string;
  ref: string;
  user: Person;
  run_id: string | null;
  report_id: string | null;
  reason: Reason;
  body: string;
  recorded_by: Person;
  status: 'active' | 'overturned';
  overturned_at: string | null;
  created_at: string;
};
export type NewInfraction = { user_id: string; report_id?: string; run?: string; reason: Reason; body: string };
// A file on a thread or a reply (pgdb: attachment). It can be downloaded only once
// the scanner has marked it clean.
export type Attachment = {
  id: string;
  reply_id: string | null;
  uploaded_by: string;
  name: string;
  content_type: string;
  size_bytes: number;
  scan_status: 'pending' | 'clean' | 'blocked';
  created_at: string;
};
// The service's defaults (api, internal/forum/attachments.go).
export const ATTACH_TYPES: Record<string, string> = { 'image/png': 'PNG', 'image/jpeg': 'JPEG', 'image/webp': 'WebP', 'application/pdf': 'PDF', 'text/plain': 'text' };
export const ATTACH_MAX = 10 * 1024 * 1024;
export const MAX_PARTICIPANTS = 10;
export const sizeText = (n: number) => (n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${Math.round(n / 1024)} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`);
// Why a file cannot be sent, or '' if it can. The service checks again.
export function fileProblem(f: File | null | undefined): string {
  if (!f) return '';
  if (!ATTACH_TYPES[f.type]) return `A ${f.name.split('.').pop()?.toUpperCase() || 'file'} file cannot be attached. Use PNG, JPEG, WebP, PDF or a text file.`;
  if (f.size <= 0) return 'The file is empty.';
  if (f.size > ATTACH_MAX) return `The file is ${sizeText(f.size)}. The limit is ${sizeText(ATTACH_MAX)}.`;
  if (f.name.length > 255 || /[\\/]/.test(f.name)) return 'Rename the file: its name is too long or has a slash.';
  return '';
}

export const reasonName: Record<Reason, string> = { abuse: 'Abuse or disrespect', copyright: 'Copyright', privacy: 'Privacy', other: 'Something else' };

export type NewThread = {
  type: ThreadType;
  run?: string;
  title: string;
  body: string;
  target?: { kind: 'thread' | 'reply'; id: string };
  subject?: { type: string; ref: string } | null;
  // Note readers, as user ids.
  audience?: string[];
  // A post report needs one (pgdb, thread.reason).
  reason?: Reason;
  // A grievance may appeal an infraction.
  infraction_id?: string;
};

// mine: only the caller's own threads (the only list a suspended user may ask for).
export type ListFilter = { type?: ThreadType; run?: string; status?: string; q?: string; mine?: boolean };

// Words for the screens. Status is always shown as text, never colour alone (ui.md, Accessibility).
// The names of pgdb's forum database (src/forum, thread_type).
export const typeName: Record<ThreadType, string> = {
  discussion: 'Discussion',
  post_report: 'Report on a post',
  content_report: 'Content problem report',
  grievance: 'Grievance',
  staff_note: 'Internal note'
};
export const typePlural: Record<ThreadType, string> = {
  discussion: 'Discussions',
  post_report: 'Reports on posts',
  content_report: 'Content problem reports',
  grievance: 'Grievances',
  staff_note: 'Internal notes'
};

// Discussions and internal notes have no assignee (pgdb, thread_participants check).
export const assignable = (t: Pick<Thread, 'type'>) => t.type !== 'discussion' && t.type !== 'staff_note';

export const statusName: Record<string, string> = {
  open: 'Open',
  in_progress: 'In progress',
  resolved: 'Resolved',
  dismissed: 'Dismissed',
  withdrawn: 'Withdrawn',
  locked: 'Locked',
  hidden: 'Hidden',
  removed: 'Removed',
  closed: 'Closed'
};

// Allowed changes (api.md 2.1, Transitions), for the handler panel.
export function nextStatuses(t: Thread): string[] {
  if (t.type === 'discussion') return t.status === 'open' ? ['locked', 'hidden', 'removed'] : ['locked', 'hidden'].includes(t.status) ? ['open'] : [];
  if (t.type === 'staff_note') return t.status === 'open' ? ['closed'] : ['open'];
  if (t.status === 'open') return ['in_progress', 'resolved', 'dismissed'];
  if (t.status === 'in_progress') return ['resolved', 'dismissed'];
  if (['resolved', 'dismissed'].includes(t.status)) return ['open'];
  return [];
}

export const needsResolution = (s: string) => s === 'resolved' || s === 'dismissed';
export const isLive = (t: Pick<Thread, 'status'>) => t.status === 'open' || t.status === 'in_progress';
export const isUuid = (s: string) => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(s.trim());
export const MAX_AUDIENCE = 50;
export const isOverdue = (t: Pick<Thread, 'status' | 'due_at'>, now = Date.now()) => !!t.due_at && isLive(t) && new Date(t.due_at).getTime() < now;
