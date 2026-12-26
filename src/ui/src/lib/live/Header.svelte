<script lang="ts">
  // The header in live mode: the flows that talk to the API, and who is signed in.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { API, devAuth, devAuthInBuild } from '#lib/api/client.ts';
  import { activeUser, isStaff, session, signOut } from '#lib/api/session.svelte.ts';

  const links = $derived(
    (
      [
        ['/', 'Catalogue', true],
        ['/search', 'Search lessons', true],
        ['/me', 'My learning', !!session.me && activeUser()],
        ['/staff/runs', 'Runs', isStaff()]
      ] as [string, string, boolean][]
    ).filter((l) => l[2])
  );

  async function out() {
    signOut();
    await goto('/');
  }
</script>

<header class="border-b border-gray-500 p-3">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <nav aria-label="Main" class="flex flex-wrap items-center gap-3">
      {#each links as [href, label] (href)}
        <a class="underline aria-[current=page]:font-bold" {href} aria-current={page.url.pathname === href ? 'page' : undefined}>{label}</a>
      {/each}
    </nav>
    <nav aria-label="Account" class="flex flex-wrap items-center gap-3 text-sm">
      {#if session.me}
        <span>Signed in as <strong>{session.me.display_name ?? session.me.email}</strong>{session.me.status !== 'active' ? ` (${session.me.status})` : ''}</span>
        <button class="underline" onclick={out}>Sign out</button>
      {:else}
        <a class="underline" href="/signin">Sign in</a>
      {/if}
    </nav>
  </div>
  <p class="mt-2 text-sm">Live mode: data comes from the API at {API}.</p>
</header>
{#if devAuth && devAuthInBuild}
  <p class="border-b border-gray-500 p-2 text-sm font-bold" role="note">Development sign-in is on in this build: anyone who opens this site can sign in as any user. Keep it behind a password page, for demos only.</p>
{/if}
{#if session.error}
  <p class="border-b border-gray-500 p-2 text-sm" role="alert">Could not load your account: {session.error}</p>
{/if}
