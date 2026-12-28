<script lang="ts">
  import { onDestroy } from 'svelte';
  let mounted = true;
  onDestroy(() => { mounted = false; });
  // Dev sign-in for local demos. The API must run with DEV_AUTH=1, which it
  // allows only with APP_ENV=development. A name that is new to the API makes
  // a new User at first sign-in (api.md flow 1), who then needs on-boarding.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import { devAuth } from '#lib/api/client.ts';
  import { session, signIn } from '#lib/api/session.svelte.ts';

  let name = $state('');
  let nameError = $state('');
  let busy = $state(false);

  async function go(who: string) {
    nameError = /^[a-z][a-z0-9_]{0,31}$/.test(who) ? '' : 'Use lower-case letters, digits or _, starting with a letter (at most 32).';
    if (nameError) return;
    if (busy) return;
    busy = true;
    const ok = await signIn(who);
    busy = false;
    if (!ok || !mounted || !session.me) return;
    // Only a local path is followed.
    const next = page.url.searchParams.get('next');
    const safe = next && /^\/(?![/\\])/.test(next) ? next : '/me';
    await goto(session.me.onboarding.finished ? safe : `/onboarding?next=${encodeURIComponent(safe)}`);
  }
</script>

<Page title="Sign in" scenarios="01, 02">
  {#if !devAuth}
    <p>Sign-in through the OIDC provider is not connected in the UI yet. For a local demo, run <code>npm run dev:api</code> with <code>VITE_DEV_AUTH=1</code> (as <code>.env.api</code> does) against an API run with <code>DEV_AUTH=1</code>. A built copy also needs <code>VITE_DEV_AUTH_BUILD=1</code>.</p>
  {:else}
  <p>Development sign-in, for local demos only: the API accepts these unsigned tokens only with <code>DEV_AUTH=1</code> and <code>APP_ENV=development</code>. The real system signs in through the OIDC provider. Pick a name.</p>
  <div class="flex flex-wrap gap-2">
    <Button onclick={() => go('priya')} disabled={busy}>priya (author of a draft run, in the demo data)</Button>
    <Button onclick={() => go('asha')} disabled={busy}>asha (a learner)</Button>
  </div>
  <Input label="Or another name" bind:value={name} error={nameError} autocomplete="off" />
  <Button variant="primary" onclick={() => go(name.trim())} disabled={busy}>Sign in</Button>
  {#if session.error}<p role="alert">{session.error}</p>{/if}
  {/if}
</Page>
