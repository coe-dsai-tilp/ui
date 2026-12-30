// Who is using the forum, and what they may create and handle on the platform.
import { api, live } from './api.ts';
import { stub } from './stub.svelte.ts';
import { noCaps, type Caps, type Person } from './types.ts';

export const session = $state<{ me: Person | null; caps: Caps; ready: boolean; error: string }>({
  me: null,
  caps: noCaps(),
  ready: false,
  error: ''
});

let seq = 0;
export async function refresh() {
  const n = ++seq;
  try {
    const me = await api.me();
    const caps = me ? await api.caps() : noCaps();
    if (n !== seq) return;
    Object.assign(session, { me, caps, error: '' });
  } catch (e) {
    if (n !== seq) return;
    Object.assign(session, { me: null, caps: noCaps(), error: e instanceof Error ? e.message : String(e) });
  } finally {
    if (n === seq) session.ready = true;
  }
}

// In stub mode, switching persona is signing in as someone else.
export const persona = () => (live ? '' : stub.persona);
export const handler = () => session.caps.handle.length > 0;
export const recorder = () => session.caps.infraction_record;

// A message for the next screen, such as "Sent, but the file could not be attached".
export const flash = $state<{ text: string; tone: 'ok' | 'alert' }>({ text: '', tone: 'ok' });
