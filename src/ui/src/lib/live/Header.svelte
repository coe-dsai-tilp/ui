<script lang="ts">
  // The header in live mode: the flows that talk to the API, and who is signed in.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { API, devAuth, devAuthInBuild } from '#lib/api/client.ts';
  import { activeUser, holds, isStaff, session, signOut } from '#lib/api/session.svelte.ts';
  import Brand from '#lib/components/Brand.svelte';
  import { FORUM_UI, forumLinks } from '#lib/api/forum.ts';

  const links = $derived(
    (
      [
        ['/', 'Catalogue', true],
        ['/search', 'Search lessons', true],
        ['/me', 'My learning', !!session.me && activeUser()],
        ['/staff/runs', 'Runs', isStaff()],
        ['/staff/courses', 'Courses', holds('course.create') || holds('course.update')],
        ['/staff/question-banks', 'Question banks', holds('qb.write')],
        ['/staff/roles', 'Roles', holds('role.read')],
        ['/admin/users', 'Users', holds('user.read')],
        ['/admin/settings', 'Settings', holds('setting.update')],
        ['/admin/audit', 'Audit log', holds('audit.read')]
      ] as [string, string, boolean][]
    ).filter((l) => l[2])
  );

  async function out() {
    signOut();
    await goto('/');
  }
</script>

<header class="z-10 border-t-4 border-b border-t-maroon border-b-line bg-card md:sticky md:top-0">
  <div class="mx-auto flex max-w-(--page-w,56rem) flex-wrap items-center justify-between gap-x-8 gap-y-2 px-4 pt-3 pb-1 md:px-6">
    <Brand />
    <nav aria-label="Main" class="order-3 flex w-full flex-wrap items-center gap-x-6 gap-y-2 border-t border-line pt-2 text-sm">
      {#each links as [href, label] (href)}
        <a class="border-b-2 border-transparent py-1 font-medium text-ink no-underline hover:text-maroon aria-[current=page]:border-maroon aria-[current=page]:font-semibold aria-[current=page]:text-maroon" {href} aria-current={page.url.pathname === href ? 'page' : undefined}>{label}</a>
      {/each}
    </nav>
    <nav aria-label="Account" class="order-2 flex flex-wrap items-center gap-3 text-[13px] text-muted md:ml-auto">
      {#if session.me}
        <span>Signed in as <strong>{session.me.display_name ?? session.me.email}</strong>{session.me.status !== 'active' ? ` (${session.me.status})` : ''}</span>
        <a class="underline" href="/me/notices">Notices</a>
        <a class="underline" href="/me/profile">Profile</a>
        <a class="underline" href="/me/privacy">Privacy</a>
        {#if FORUM_UI}<a class="underline" href={forumLinks.grievance}>Complain to the Grievance Officer</a>{/if}
        <button class="min-h-8 rounded-md px-1 text-maroon underline underline-offset-2" onclick={out}>Sign out</button>
      {:else}
        <a class="underline" href="/signin">Sign in</a>
      {/if}
    </nav>
  </div>
  <div class="border-t border-line bg-page"><p class="mx-auto max-w-(--page-w,56rem) px-4 py-1.5 text-xs text-muted md:px-6">Live mode: data comes from the API at {API}.</p></div>
</header>
{#if devAuth && devAuthInBuild}
  <p class="border-b border-line bg-warn-soft px-4 py-2 text-sm font-semibold text-warn" role="note">Development sign-in is on in this build: anyone who opens this site can sign in as any user. Keep it behind a password page, for demos only.</p>
{/if}
{#if session.error}
  <p class="border-b border-line bg-brand-soft px-4 py-2 text-sm text-brand" role="alert">Could not load your account: {session.error}</p>
{/if}
