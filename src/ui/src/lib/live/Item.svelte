<script lang="ts">
  // One lesson of a run (api.md 5.6, 5.7):
  // - GET /runs/{run} and GET /runs/{run}/items: the item, its read decision
  //   and its neighbours for Previous and Next;
  // - GET /users/me/enrolments and GET /enrolments/{id}/progress: the caller's
  //   enrolment and the item's state;
  // - PUT /enrolments/{id}/progress/{item_id} {state} to mark it.
  // A public item opens at its public address. A gated item is served by the
  // content edge after GET /runs/{run}/items/{item_id} redirects there with a
  // signed ticket; the browser cannot send the sign-in token on a plain link,
  // so gated items do not open from here until the edge takes a cookie.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import { ApiError, all, authSnapshot, currentAuth, get, latestRead, message, put } from '#lib/api/client.ts';
  import { activeUser, session } from '#lib/api/session.svelte.ts';
  import type { Enrolment, OutlineItem, Progress, Run } from '#lib/api/schema.ts';
  import { say } from '#lib/stub/db.svelte.ts';
  import { onDestroy } from 'svelte';
  import { FORUM_UI, forumLinks } from '#lib/api/forum.ts';

  let { id, item: itemId }: { id: string; item: string } = $props();
  // False once the learner has left the lesson page, so a late failure is said there instead.
  let mounted = true;
  onDestroy(() => { mounted = false; });
  let run: Run | null = $state(null);
  let items: OutlineItem[] = $state([]);
  let mine: Enrolment | null = $state(null);
  let progress: Progress[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let status = $state(0);
  let busy = $state(false);
  let note = $state('');
  let failed = $state('');

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const key = id;
    const signed = session.me?.id;
    loading = true;
    error = '';
    status = 0;
    note = failed = '';
    (async () => {
      try {
        const r = await get<Run>(`/runs/${encodeURIComponent(key)}`);
        const list = await all<OutlineItem>(`/runs/${encodeURIComponent(r.id)}/items`);
        let e: Enrolment | null = null;
        let done: Progress[] = [];
        if (signed && activeUser()) {
          const enrolments = await all<Enrolment>('/users/me/enrolments');
          // A completed or certified enrolment still has its progress to show.
          e = enrolments.find((x) => x.run.id === r.id && x.status === 'enrolled') ?? enrolments.find((x) => x.run.id === r.id && ['completed', 'certified'].includes(x.status as string)) ?? null;
          if (e) done = await all<Progress>(`/enrolments/${encodeURIComponent(e.id)}/progress`);
        }
        if (!current()) return;
        run = r;
        items = list;
        mine = e;
        progress = done;
      } catch (e) {
        if (!current()) return;
        status = e instanceof ApiError ? e.status : 0;
        error = message(e);
      } finally {
        if (current()) loading = false;
      }
    })();
    return () => reads.invalidate();
  });

  // A note belongs to the lesson it was about: moving to another lesson clears it.
  $effect(() => {
    void itemId;
    note = failed = '';
  });

  const at = $derived(items.findIndex((i) => i.item_id === itemId));
  const item = $derived(at >= 0 ? items[at] : null);
  const stateOf = $derived(progress.find((p) => p.item_id === itemId)?.state ?? 'not_started');
  const reason = (i: OutlineItem) => {
    const r = String(i.read.reason ?? 'not open').split('/').pop()!;
    if (r === 'not-yet-available') return `Opens ${i.read.available_from ?? 'later'}.`;
    if (r === 'sign-in-required') return 'Sign in to read this.';
    if (r === 'enrolment-required') return 'Enrol in this run to read this.';
    return r.replaceAll('-', ' ') + '.';
  };

  async function mark(state: 'in_progress' | 'done') {
    if (!mine || !item) return;
    // The lesson this mark is for. If the learner presses Next before the answer
    // comes, the answer must not show on the next lesson.
    const marked = item.item_id;
    const enrolment = mine.id;
    const title = item.title || item.item_id;
    const auth = authSnapshot();
    busy = true;
    note = failed = '';
    try {
      const p = await put<Progress>(`/enrolments/${encodeURIComponent(enrolment)}/progress/${encodeURIComponent(marked)}`, { state });
      // Only into the progress of the enrolment still shown (another run may be open now).
      if (mine?.id === enrolment) progress = [...progress.filter((x) => x.item_id !== marked), p];
      if (itemId === marked) note = state === 'done' ? 'Marked done.' : 'Marked in progress.';
    } catch (e) {
      if (mounted && itemId === marked) failed = message(e);
      // The learner went to another lesson or page meanwhile: say which lesson
      // was not marked, unless someone else has signed in since.
      else if (currentAuth(auth)) say(`"${title}" was not marked ${state === 'done' ? 'done' : 'in progress'}: ${message(e)}`);
    } finally {
      busy = false;
    }
  }
</script>

{#if loading}
  <Page title="Lesson"><p>Loading...</p></Page>
{:else if status === 404 || (run && !item)}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if error}
  <Page title="Lesson"><p role="alert">{error}</p></Page>
{:else if run && item}
  <Page title={item.title || item.item_id} scenarios="05, 10, 11">
    <p><a class="underline" href="/runs/{run.id}">{run.name}</a> / {item.item_id}</p>
    {#if !item.read.allowed}
      <Box title="Not available">
        <p>{reason(item)}
          {#if String(item.read.reason ?? '').endsWith('sign-in-required')}
            <a class="underline" href="/signin?next=/runs/{run.id}/items/{item.item_id}">Sign in</a>
          {:else if String(item.read.reason ?? '').endsWith('enrolment-required')}
            <a class="btn-main" href="/runs/{run.id}/enrol">Enrol</a>
          {/if}
        </p>
      </Box>
    {:else}
      <Box title="Content">
        <p class="text-sm">Kind: {item.kind || 'not set'}. Served as: {item.read.via}.</p>
        {#if item.read.via === 'public' && item.read.href}
          <p><a class="btn-main" href={item.read.href} target="_blank" rel="noopener">Open the lesson</a></p>
        {:else}
          <p>This lesson is gated: only enrolled learners may read it, through the content edge. The edge is not connected to the UI yet, so it does not open from here.</p>
        {/if}
        {#if !item.title}<p class="text-sm">Lesson titles and kinds come from the revision manifest, which no worker builds yet, so the item id is shown.</p>{/if}
      </Box>
      {#if mine}
        <Box title="Your progress">
          <p>State: {stateOf.replaceAll('_', ' ')}.</p>
          {#if mine.status === 'enrolled'}
            <div class="flex gap-2">
              {#if stateOf === 'not_started'}<Button onclick={() => mark('in_progress')} disabled={busy}>Mark in progress</Button>{/if}
              {#if stateOf !== 'done'}<Button onclick={() => mark('done')} disabled={busy}>Mark done</Button>{/if}
            </div>
          {:else}
            <p class="text-sm">You {(mine.status as string) === 'certified' ? 'completed this run and have its certificate' : 'completed this run'}.</p>
          {/if}
          {#if note}<p class="text-sm" role="status">{note}</p>{/if}
          {#if failed}<p class="text-sm" role="alert">{failed}</p>{/if}
          <p class="text-sm"><a class="btn-ghost" href="/me/enrolments/{mine.id}">All progress in this run</a></p>
        </Box>
      {/if}
    {/if}
    {#if FORUM_UI && session.me}<p class="text-sm"><a class="underline" href={forumLinks.problem(run, item.item_id)}>Report a problem with this item</a></p>{/if}
    <nav aria-label="Items" class="flex justify-between">
      {#if items[at - 1]}<a class="btn-ghost" href="/runs/{run.id}/items/{items[at - 1].item_id}">Previous</a>{:else}<span></span>{/if}
      {#if items[at + 1]}<a class="btn-main" href="/runs/{run.id}/items/{items[at + 1].item_id}">Next</a>{/if}
    </nav>
  </Page>
{/if}
