<script lang="ts">
  // Live mode only: development sign-in with an unsigned dev:<name> token, as in
  // the platform UI. The real sign-in is OIDC, which the UI does not have yet.
  import { page } from '$app/state';
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import Input from '#lib/components/Input.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import { devAuth, live, token } from '#lib/forum/live.ts';
  import { refresh, session } from '#lib/forum/session.svelte.ts';

  let name = $state('');
  let err = $state('');
  const next = page.url.searchParams.get('next') ?? '/';
  const names = [['asha', 'a learner of Python, Winter 2026'], ['meera', 'a forum moderator'], ['priya', 'an author of Python, Winter 2026'], ['gopal', 'the Grievance Officer']];

  async function as(who: string) {
    err = /^[a-z0-9_.-]{1,40}$/.test(who) ? '' : 'Use small letters, digits, dot, dash or underscore.';
    if (err) return;
    token.set(`dev:${who}`);
    await refresh();
    if (session.me) await goto(next.startsWith('/') ? next : '/');
    else err = session.error || 'Sign-in failed.';
  }
</script>

<Page title="Sign in">
  {#if !live || !devAuth}
    <Note>Sign-in is not connected: the real sign-in is OIDC.</Note>
  {:else}
    <div class="card max-w-lg space-y-4 rounded-card border border-line bg-card p-4 shadow-card md:p-5">
      <p class="text-sm">Development sign-in, as the platform UI has. The same people as the demo data of the API.</p>
      <div class="grid gap-2">
        {#each names as [n, about] (n)}
          <button type="button" class="btn-ghost justify-start text-left" onclick={() => as(n)}><span><strong>{n}</strong> <span class="font-normal text-muted">({about})</span></span></button>
        {/each}
      </div>
      <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); as(name.trim()); }}>
        <div class="min-w-0 flex-1"><Input label="Or another name" error={err} bind:value={name} /></div>
        <Button variant="primary" type="submit">Sign in</Button>
      </form>
    </div>
  {/if}
</Page>
