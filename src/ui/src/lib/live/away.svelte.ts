// For a save or an action whose answer can come after the person has left the page.
//
// Call away() while the component starts. For each save or action, at() keeps the
// address it starts on and gives a check that is false once the person is leaving:
// a navigation has started (it waits for the pending request before the address
// changes), the address is another, or the page is gone. tell(m, auth) then puts
// the message on the page the person ends up on: after the old page has gone, so
// the layout's clearing on a new page does not remove it, or after the navigation
// if this page stays (another run's address, or a cancelled navigation). With now,
// it is shown at once. It is dropped if someone else has signed in meanwhile.
import { onDestroy } from 'svelte';
import { afterNavigate } from '$app/navigation';
import { navigating, page } from '$app/state';
import { authSnapshot, currentAuth } from '#lib/api/client.ts';
import { say } from '#lib/stub/db.svelte.ts';

type Auth = ReturnType<typeof authSnapshot>;

export function away() {
  let gone = false;
  let pending: { m: string; auth: Auth } | null = null;
  const show = (m: string, auth: Auth) => { if (currentAuth(auth)) say(m); };
  const flush = () => {
    if (!pending) return;
    const p = pending;
    pending = null;
    // After the new page is in place (the layout clears the message on a new address).
    setTimeout(() => show(p.m, p.auth), 0);
  };
  onDestroy(() => { gone = true; flush(); });
  // This page stays: the navigation went to its own address, or was cancelled.
  afterNavigate(() => { if (!gone) flush(); });
  return {
    at() {
      const path = page.url.pathname;
      return () => !gone && page.url.pathname === path && !navigating.to;
    },
    tell(m: string, auth: Auth, now = false) {
      if (gone || now || !navigating.to) return show(m, auth);
      pending = { m, auth };
    }
  };
}
