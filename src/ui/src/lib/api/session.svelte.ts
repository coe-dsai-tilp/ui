// Who is signed in, in live mode. The API decides every rule; this only keeps
// the answers of GET /users/me (api.md 5.1) and GET /users/me/permissions
// (api-internal.md: on a public path, for signed-in Users too) for the menus.
import { ApiError, devAuth, get, message, setToken, token, whenUnauthorized } from './client.ts';
import type { User } from './schema.ts';
import type { UserNext } from './pending.ts';

// The permissions of the run actions (api.md 5.4); holding any opens the staff run pages.
export const STAFF = ['run.write', 'run.submit', 'run.approve', 'run.reject', 'run.create', 'run.takedown', 'run.restore'] as const;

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
export const isStaff = () => session.held.length > 0;
// True when the user holds the permission at this Run, or at a wider scope.
// A course or org grant is not matched to the Run here, so the button can show
// where the API then refuses; the API's answer is shown as it comes.
export const may = (permission: string, runId?: string) =>
  session.held.some((h) => h.permission === permission && (h.scope.type !== 'run' || !runId || h.scope.id === runId));

export async function load() {
  session.error = '';
  if (!token()) {
    session.me = null;
    session.held = [];
    session.ready = true;
    return;
  }
  try {
    session.me = await get<User>('/users/me');
    const p = await get<{ items: Held[] }>(`/users/me/permissions?names=${STAFF.join(',')}`);
    session.held = p.items;
  } catch (e) {
    session.me = null;
    session.held = [];
    // A 401 has already cleared the session (whenUnauthorized below); add the API's words.
    session.error = e instanceof ApiError && e.status === 401 ? `${session.error} (${message(e)})` : message(e);
  }
  session.ready = true;
}

// Local demos only: the API accepts unsigned dev:<name> tokens when it runs
// with DEV_AUTH=1. The real system signs in through the OIDC provider.
export async function signIn(name: string) {
  if (!devAuth) throw new Error('Dev sign-in is off (VITE_DEV_AUTH is not 1).');
  setToken(`dev:${name}`);
  await load();
  if (!session.me) setToken(null);
}

// When any request is refused with 401, the token is dropped and the session
// cleared, so every page shows its signed-out state and the header offers
// "Sign in" again.
whenUnauthorized(() => {
  setToken(null);
  session.me = null;
  session.held = [];
  session.error = 'The API did not accept your sign-in. Sign in again.';
});

export function signOut() {
  session.error = '';
  setToken(null);
  session.me = null;
  session.held = [];
}
