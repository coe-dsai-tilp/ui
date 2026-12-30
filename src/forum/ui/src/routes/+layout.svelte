<script lang="ts">
  import '../app.css';
  import { page } from '$app/state';
  import Brand from '#lib/components/Brand.svelte';
  import TabBar from '#lib/components/TabBar.svelte';
  import { live, PLATFORM } from '#lib/forum/api.ts';
  import { token, devAuth } from '#lib/forum/live.ts';
  import { personaKeys, people, stub } from '#lib/forum/stub.svelte.ts';
  import { handler, refresh, session } from '#lib/forum/session.svelte.ts';

  let { children } = $props();

  // Stub mode: ?as=<persona> picks a persona, so a screen can be linked.
  if (!live) {
    const asked = page.url.searchParams.get('as');
    stub.persona = asked && personaKeys.includes(asked) ? asked : (sessionStorage.getItem('forum-persona') ?? 'asha');
  }
  $effect(() => {
    if (!live) sessionStorage.setItem('forum-persona', stub.persona);
    stub.persona;
    refresh();
  });

  const notes = $derived(session.caps.handle.includes('staff_note') || session.caps.create.includes('staff_note'));
  const links = $derived(
    ([
      ['/', 'Discussions', true],
      ['/me', 'My threads', !!session.me],
      ['/queue', 'Work queue', handler()],
      ['/notes', 'Internal notes', notes],
      ['/infractions', 'Infractions', session.caps.infraction_record],
      ['/grievances/new', 'Complain', !!session.me]
    ] as [string, string, boolean][]).filter((l) => l[2])
  );
  const tabs = $derived(
    ([
      ['/', 'Discussions', 'chat', true],
      ['/me', 'My threads', 'inbox', !!session.me],
      ['/queue', 'Queue', 'flag', handler()]
    ] as [string, string, string, boolean][]).filter((t) => t[3]).map(([h, l, i]) => [h, l, i] as [string, string, string])
  );
  const on = (href: string) => (href === '/' ? page.url.pathname === '/' || page.url.pathname.startsWith('/runs/') : page.url.pathname.startsWith(href));
  const about = $derived(people.find((p) => p.key === stub.persona)?.about ?? 'not signed in');

  function signOut() {
    token.set('');
    refresh();
  }
</script>

<div class="flex min-h-dvh flex-col overflow-x-clip" style="--page-w: 68rem">
<a class="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:m-2 focus:rounded-field focus:bg-card focus:p-3" href="#main">Skip to content</a>
<header class="z-10 border-t-4 border-b border-t-maroon border-b-line bg-card md:sticky md:top-0">
  <div class="mx-auto flex max-w-(--page-w) flex-wrap items-center justify-between gap-x-8 gap-y-2 px-4 pt-3 pb-1 md:px-6">
    <Brand />
    <nav aria-label="Account" class="order-2 -mx-4 flex w-[calc(100%+2rem)] items-center gap-3 overflow-x-auto px-4 text-[13px] whitespace-nowrap text-muted md:mx-0 md:ml-auto md:w-auto md:overflow-visible md:px-0">
      {#if session.me}<span>Signed in as <strong class="text-ink">{session.me.display_name}</strong></span>{/if}
      <a class="underline" href={PLATFORM}>Back to courses</a>
      {#if live}
        {#if session.me}<button class="underline" type="button" onclick={signOut}>Sign out</button>{:else}<a class="underline" href="/signin">Sign in</a>{/if}
      {/if}
    </nav>
    <nav aria-label="Main" class="order-3 -mx-4 flex w-[calc(100%+2rem)] gap-x-7 overflow-x-auto border-t border-line px-4 pt-2 text-sm whitespace-nowrap md:mx-0 md:w-full md:px-0">
      {#each links as [href, label] (href)}
        <a class="border-b-2 border-transparent py-1 font-medium text-ink no-underline hover:text-maroon aria-[current=page]:border-maroon aria-[current=page]:font-semibold aria-[current=page]:text-maroon" {href} aria-current={on(href) ? 'page' : undefined}>{label}</a>
      {/each}
    </nav>
  </div>
  {#if live}
    <p class="border-t border-line bg-page"><span class="mx-auto block max-w-(--page-w) px-4 py-1.5 text-xs text-muted md:px-6">Live mode: the forum service answers. {devAuth ? 'Development sign-in.' : ''}</span></p>
  {:else}
    <div class="border-t border-line bg-page"><label class="mx-auto block max-w-(--page-w) px-4 py-1.5 text-xs text-muted md:px-6">
      Prototype persona
      <select class="ml-1 min-h-7 rounded-md border border-field bg-card px-2 text-ink" bind:value={stub.persona}>
        {#each personaKeys as p (p)}<option>{p}</option>{/each}
      </select>
      <span class="ml-1">({about})</span>
    </label></div>
  {/if}
</header>
{#if session.caps.suspended}
  <p class="border-b border-line bg-warn-soft px-4 py-2 text-sm text-warn">Your account is suspended. You can still file and follow your own grievances.</p>
{/if}
<main id="main" class="mx-auto w-full max-w-(--page-w) flex-1 px-4 pt-5 pb-24 md:p-6">
  {#if !session.ready}
    <p class="text-sm text-muted">Loading...</p>
  {:else}
    {#if session.error}<p class="mb-4 rounded-field border border-line border-l-4 border-l-brand bg-card px-4 py-3 text-sm" role="alert">{session.error}</p>{/if}
    {@render children()}
  {/if}
</main>
<TabBar links={tabs} />
<!-- ui.md, Links from the platform UI: the grievance link sits in the footer. -->
<footer class="mt-10 border-t border-line bg-card py-5 pb-20 text-[13px] text-muted md:pb-5"><div class="mx-auto flex max-w-(--page-w) flex-wrap items-center justify-between gap-3 px-4 md:px-6">
  <span class="flex items-center gap-2"><img src="/ti-mark.png" alt="" class="h-5 w-auto" />Online Courses forum, Thapar Institute</span>
  <a class="underline" href="/grievances/new">Complain to the Grievance Officer</a>
</div></footer>
</div>
