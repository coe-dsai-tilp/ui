// The forum's objects, as docs/forum/api.md (commons) describes them.
// The live client (live.ts) turns the service's answers into these shapes.

export type ThreadType = 'discussion' | 'post_report' | 'content_report' | 'grievance' | 'staff_note';
export type Person = { id: string; display_name: string };
export type RunRef = { id: string; short?: string; name?: string };

export type Can = { reply: boolean; edit: boolean; withdraw: boolean; handle: boolean };

export type Thread = {
  id: string;
  ref: string;
  type: ThreadType;
  run: RunRef | null;
  subject: { type: string; ref: string } | null;
  target: { kind: 'thread' | 'reply'; id: string; excerpt?: string | null } | null;
  audience: string | null;
  author: Person;
  participants: string[];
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
};

export type ForumEvent = { id: string; actor: Person | null; action: string; detail: Record<string, unknown>; at: string };

// GET /me/capabilities: what the caller may create and handle. For the buttons only.
export type Caps = { create: string[]; handle: string[]; suspended: boolean };

export type NewThread = {
  type: ThreadType;
  run?: string;
  title: string;
  body: string;
  target?: { kind: 'thread' | 'reply'; id: string };
  subject?: { type: string; ref: string } | null;
  audience?: string;
};

export type ListFilter = { type?: ThreadType; run?: string; status?: string; q?: string };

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
export const isOverdue = (t: Pick<Thread, 'status' | 'due_at'>, now = Date.now()) => !!t.due_at && isLive(t) && new Date(t.due_at).getTime() < now;
