// Who is signed in, in live mode. The API decides every rule; this only keeps
// the answers of GET /users/me (api.md 5.1) and GET /users/me/permissions
// (api-internal.md: on a public path, for signed-in Users too) for the menus.
import { authSnapshot, currentAuth, devAuth, get, message, setToken, whenUnauthorized } from './client.ts';
import type { RunSummary, User } from './schema.ts';
import type { UserNext } from './pending.ts';

// The permissions of the run actions (api.md 5.4); holding any opens the staff run pages.
export const STAFF = ['run.write', 'run.submit', 'run.approve', 'run.reject', 'run.create', 'run.takedown', 'run.restore'] as const;
// The permissions that open the admin and staff pages: settings, the audit log,
// role grants, users, courses and question banks.
export const ADMIN = ['setting.update', 'audit.read', 'role.read', 'user.read', 'course.create', 'course.update', 'qb.write'] as const;

type Held = { permission: string; scope: { type: string; id: string | null } };

export const session = $state({
  me: null as (User & Partial<UserNext>) | null,
  held: [] as Held[],
  ready: false,
  error: ''
});

export const signedIn = () => !!session.me;
export const onboarded = () => !!session.me?.onboarding.finished;
export const activeUser = () => session.me?.status === 'active';
export const isStaff = () => activeUser() && session.held.some((h) => (STAFF as readonly string[]).includes(h.permission));
// Held at any scope. Only for showing links; the API checks the scope.
export const holds = (permission: string) => activeUser() && session.held.some((h) => h.permission === permission);
// Scope matching is only an affordance; API permission checks remain authoritative.
export const may = (permission: string, run: Pick<RunSummary, 'id' | 'course' | 'org'>) =>
  activeUser() && session.held.some((h) => h.permission === permission && (
    h.scope.type === 'platform' ||
    (h.scope.type === 'run' && h.scope.id === run.id) ||
    (h.scope.type === 'course' && h.scope.id === run.course.id) ||
    (h.scope.type === 'org' && h.scope.id === run.org.id)
  ));
export const mayManage = (run: Pick<RunSummary, 'id' | 'course' | 'org'>) =>
  STAFF.some((permission) => may(permission, run));

let loadSequence = 0;
export async function load(): Promise<boolean> {
  const n = ++loadSequence;
  const auth = authSnapshot();
  const current = () => n === loadSequence && currentAuth(auth);
  session.error = '';
  if (!auth.token) {
    session.me = null;
    session.held = [];
    session.ready = true;
    return false;
  }
  try {
    const me = await get<User & Partial<UserNext>>('/users/me');
    if (!current()) return false;
    const p = await get<{ items: Held[] }>(`/users/me/permissions?names=${[...STAFF, ...ADMIN].join(',')}`);
    if (!current()) return false;
    // Publish user and permissions together, never from different requests.
    session.me = me;
    session.held = p.items;
    return true;
  } catch (e) {
    if (current()) {
      session.me = null;
      session.held = [];
      session.error = message(e);
    }
    return false;
  } finally {
    if (current()) session.ready = true;
  }
}

// Unsigned development tokens are available only in a Vite dev session.
export async function signIn(name: string): Promise<boolean> {
  if (!devAuth) throw new Error('Dev sign-in is off.');
  setToken(`dev:${name}`);
  session.me = null;
  session.held = [];
  const auth = authSnapshot();
  const ok = await load();
  if (!currentAuth(auth)) return false;
  if (!ok) setToken(null);
  return ok;
}

whenUnauthorized((error) => {
  loadSequence++;
  setToken(null);
  session.me = null;
  session.held = [];
  session.ready = true;
  session.error = `The API did not accept your sign-in. Sign in again. (${message(error)})`;
});

export function signOut() {
  loadSequence++;
  session.error = '';
  setToken(null);
  session.me = null;
  session.held = [];
  session.ready = true;
}
