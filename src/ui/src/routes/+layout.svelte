<script lang="ts">
  import '../app.css';
  import { page } from '$app/state';
  import Msg from '#lib/components/Msg.svelte';
  import { active, can, db, forum, isStaff, me, ui } from '#lib/stub/db.svelte.ts';
  import { personas } from '#lib/stub/data.ts';
  import { live } from '#lib/api/client.ts';
  import { activeUser as liveActive, load, session } from '#lib/api/session.svelte.ts';
  import LiveHeader from '#lib/live/Header.svelte';
  import Page from '#lib/components/Page.svelte';
  import Brand from '#lib/components/Brand.svelte';
  import TabBar from '#lib/components/TabBar.svelte';
  import { FORUM_UI, forumLinks } from '#lib/api/forum.ts';

  let { children } = $props();

  // Live mode (VITE_API_URL set): the API says who is signed in.
  if (live) load();
  // The screens connected to the API. Any other screen would show stub data
  // in live mode, so it says that it is not connected instead.
  const connected = new Set(['/', '/signin', '/onboarding', '/courses/[slug]', '/runs/[id]', '/runs/[id]/enrol', '/me', '/me/enrolments/[id]', '/staff/runs', '/staff/runs/[id]', '/search', '/me/notices', '/me/profile', '/admin/settings', '/admin/audit', '/staff/roles', '/staff/runs/[id]/revisions', '/runs/[id]/items/[item]', '/me/privacy', '/admin/users', '/staff/courses', '/staff/question-banks']);
  const shown = $derived(!live || page.route.id === null || connected.has(page.route.id));

  // ?as=<persona> picks a persona, so a screen can be linked.
  const asked = page.url.searchParams.get('as');
  ui.persona = asked && personas.includes(asked) ? asked : (sessionStorage.getItem('persona') ?? 'visitor');
  $effect(() => sessionStorage.setItem('persona', ui.persona));
  $effect(() => {
    page.url.pathname;
    ui.message = '';
  });

  // Phone tab bar: the three learner places.
  const tabs = $derived(
    (
      [
        ['/', 'Courses', 'book', true],
        ['/search', 'Search', 'search', true],
        ['/me', 'My learning', 'play', live ? !!session.me && liveActive() : active()]
      ] as [string, string, string, boolean][]
    )
      .filter((t) => t[3])
      .map(([h, l, i]) => [h, l, i] as [string, string, string])
  );

  // Creator and admin screens are desktop first: a wider page and, on a desktop, the menu as a side menu.
  let headH = $state(0);
  const wide = $derived(/^\/(staff|admin)(\/|$)/.test(page.url.pathname));

  const unread = $derived((db.notices[ui.persona] ?? []).filter((n) => !n.read_at).length);

  // One menu group per role. A link shows only to a persona that may use it.
  type Link = readonly [string, string, boolean];
  const groups = $derived(
    (
      [
        ['Learn', [
          ['/', 'Catalogue', true],
          ['/me', 'My learning', active()],
          ['/me/notices', `Notices (${unread})`, !!me()]
        ]],
        ['Teach', [
          ['/staff/runs', 'Runs', isStaff()],
          ['/staff/courses', 'Courses', can('course.update')],
          ['/staff/question-banks', 'Question bank', can('qb.write')],
          ['/staff/roles', 'Roles', can('role.read')]
        ]],
        ['Administer', [
          ['/admin/users', 'Users', can('user.read')],
          ['/admin/audit', 'Audit', can('audit.read')],
          ['/admin/settings', 'Settings', can('setting.update')],
          ['/admin/incidents', 'Incidents', can('incident.manage') || can('user.suspend')]
        ]]
      ] as [string, Link[]][]
    )
      .map(([name, links]) => [name, links.filter((l) => l[2])] as const)
      .filter(([, links]) => links.length)
  );
</script>

<!-- Full-height column, so the footer sits at the bottom of short pages. --page-w is the page width: wider for creator and admin screens. -->
<div class="flex min-h-dvh flex-col overflow-x-clip" class:with-side={wide} style="--page-w: {wide ? '76rem' : '68rem'}; --head-h: {headH}px">
<a class="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:m-2 focus:rounded-field focus:bg-card focus:p-3" href="#main">Skip to content</a>
<div class="z-10 md:sticky md:top-0" bind:clientHeight={headH}>
{#if live}
<LiveHeader />
{:else}
<header class="z-10 border-t-4 border-b border-t-maroon border-b-line bg-card md:sticky md:top-0">
  <div class="mx-auto flex max-w-(--page-w,56rem) flex-wrap items-center justify-between gap-x-8 gap-y-2 px-4 pt-3 pb-1 md:px-6">
    <Brand />
    <nav aria-label="Main" class="order-3 -mx-4 flex w-[calc(100%+2rem)] gap-x-8 overflow-x-auto border-t border-line px-4 pt-2 text-sm whitespace-nowrap md:mx-0 md:w-full md:flex-wrap md:overflow-visible md:px-0 md:whitespace-normal">
      {#each groups as [name, links] (name)}
        <div class="flex shrink-0 items-center gap-3 md:flex-wrap">
          <span class="text-[11px] font-semibold tracking-wider text-muted uppercase">{name}</span>
          {#each links as [href, label] (href)}
            <a class="border-b-2 border-transparent py-1 font-medium text-ink no-underline hover:text-maroon aria-[current=page]:border-maroon aria-[current=page]:font-semibold aria-[current=page]:text-maroon" {href} aria-current={page.url.pathname === href ? 'page' : undefined}>{label}</a>
          {/each}
          {#if name === 'Learn' && can('report.handle')}
            <a class="font-medium text-ink no-underline hover:text-maroon" href={forum.queue}>Forum moderation (forum service)</a>
          {/if}
        </div>
      {/each}
    </nav>
    <nav aria-label="Account" class="order-2 -mx-4 flex w-[calc(100%+2rem)] items-center gap-3 overflow-x-auto px-4 text-[13px] whitespace-nowrap text-muted md:mx-0 md:ml-auto md:w-auto md:flex-wrap md:overflow-visible md:px-0 md:whitespace-normal">
      {#if me()}
        <span>Signed in as <strong>{me()?.display_name}</strong>{me()?.status !== 'active' ? ` (${me()?.status})` : ''}</span>
        <a class="underline" href="/me/profile">Profile</a>
        <a class="underline" href="/me/privacy">Privacy</a>
        <a class="underline" href={forum.grievance}>Complain to the Grievance Officer</a>
        <a class="underline" href="/signin">Switch account</a>
      {:else}
        <a class="underline" href="/signin">Sign in</a>
      {/if}
    </nav>
  </div>
  <div class="border-t border-line bg-page"><label class="mx-auto block max-w-(--page-w,56rem) px-4 py-1.5 text-xs text-muted md:px-6">
    Prototype persona
    <select class="ml-1 min-h-7 rounded-md border border-field bg-card px-2 text-ink" bind:value={ui.persona}>
      {#each personas as p (p)}<option>{p}</option>{/each}
    </select>
  </label></div>
</header>
{#if me()?.status === 'suspended'}
  <p class="border-b border-line bg-warn-soft px-4 py-2 text-sm text-warn">Your account is suspended. You can read your notices and file or follow your own grievances.</p>
{:else if me()?.status === 'erasure_pending'}
  <p class="border-b border-line bg-warn-soft px-4 py-2 text-sm text-warn">Your account is being erased. It is suspended until then.</p>
{/if}
{/if}
</div>
<main id="main" class="mx-auto w-full max-w-(--page-w) flex-1 px-4 pt-5 pb-24 md:p-6">
  <Msg />
  {#if !live || session.ready}
    {#if shown}
      {@render children()}
    {:else}
      <Page title="Not connected in live mode"><p>This screen still uses stub data, so it is off in live mode. Run <code>npm run dev</code> to see it. <a class="underline" href="/">Back to the catalogue</a></p></Page>
    {/if}
  {:else}
    <p>Loading your account...</p>
  {/if}
</main>
<TabBar links={tabs} />
<!-- docs/forum/ui.md: the grievance link sits in the footer and the account menu. -->
<footer class="mt-10 border-t border-line bg-card py-5 pb-20 text-[13px] text-muted md:pb-5"><div class="mx-auto flex max-w-(--page-w) flex-wrap px-4 md:px-6 items-center justify-between gap-3"><span class="flex items-center gap-2"><img src="/ti-mark.png" alt="" class="h-5 w-auto" />Online Courses, Thapar Institute</span>
  {#if live && FORUM_UI}<a class="underline" href={forumLinks.grievance}>Complain to the Grievance Officer</a>{:else if live}<span>Grievance service is not connected in live mode.</span>{:else}<a class="underline" href={forum.grievance}>Complain to the Grievance Officer</a>{/if}
</div></footer>
</div>
