<script lang="ts">
  import { onDestroy } from 'svelte';
  let mounted = true;
  onDestroy(() => { mounted = false; });
  // GET /enrolments/{id}, GET /enrolments/{id}/progress, GET /runs/{run}/items,
  // PUT /enrolments/{id}/progress/{item_id} and POST /enrolments/{id}/complete (api.md 5.7).
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import { ApiError, all, get, message, latestRead, authSnapshot, currentAuth, post, put } from '#lib/api/client.ts';
  import { activeUser, session } from '#lib/api/session.svelte.ts';
  import { say } from '#lib/stub/db.svelte.ts';
  import type { Enrolment, OutlineItem, Progress } from '#lib/api/schema.ts';

  let { id }: { id: string } = $props();
  let e: Enrolment | null = $state(null);
  let items: OutlineItem[] = $state([]);
  let progress: Progress[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let missing = $state(false);
  let busy = $state(false);
  let markAll = $state(false);

  const reads = latestRead();
  async function refresh() {
    const current = reads.start();
    loading = true;
    error = '';
    missing = false;
    try {
      const got = await get<Enrolment>(`/enrolments/${encodeURIComponent(id)}`);
      if (!current()) return;
      const [list, done] = await Promise.all([all<OutlineItem>(`/runs/${got.run.id}/items`), all<Progress>(`/enrolments/${got.id}/progress`)]);
      if (!current()) return;
      e = got;
      items = list;
      progress = done;
      error = '';
      missing = false;
    } catch (err) {
      if (!current()) return;
      if (err instanceof ApiError && err.status === 404) missing = true;
      else error = message(err);
    } finally {
      if (current()) loading = false;
    }
  }

  $effect(() => {
    id;
    markAll = false;
    if (session.me && activeUser()) refresh();
    return () => reads.invalidate();
  });

  const stateOf = (itemId: string) => progress.find((p) => p.item_id === itemId)?.state ?? 'not_started';
  const done = $derived(items.filter((i) => stateOf(i.item_id) === 'done').length);

  // what: names the action, for a failure shown after the learner moved on.
  async function act(run: () => Promise<unknown>, ok: string, what: string) {
    if (busy || !activeUser() || e?.status !== 'enrolled') return;
    const auth = authSnapshot();
    const route = id;
    const stillHere = () => mounted && currentAuth(auth) && id === route;
    busy = true;
    try {
      await run();
      if (!stillHere()) return;
      say(ok);
      await refresh();
    } catch (err) {
      if (stillHere()) say(message(err));
      // Moved to another page meanwhile: still say that it failed, and what failed.
      else if (currentAuth(auth)) say(`${what} failed: ${message(err)}`);
    } finally {
      busy = false;
    }
  }

  const canMark = (item: OutlineItem) => item.read.allowed && !item.flags?.hidden;
  const unavailable = (item: OutlineItem) => item.read.available_from
    ? `Opens ${item.read.available_from}`
    : String(item.read.reason ?? 'Not available').split('/').pop()!.replaceAll('-', ' ');
  const markDone = (itemId: string) => {
    if (!items.some((item) => item.item_id === itemId && canMark(item))) return;
    return act(() => put(`/enrolments/${e!.id}/progress/${encodeURIComponent(itemId)}`, { state: 'done' }), `${itemId} marked done.`, `Marking ${items.find((i) => i.item_id === itemId)?.title || itemId} done (${e!.run.name})`);
  };
  const complete = () => act(() => post(`/enrolments/${e!.id}/complete`, { mark_items_done: markAll }), 'Marked complete.', `Marking ${e!.run.name} complete`);
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p>Sign in to view progress.</p></Page>
{:else if !activeUser()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else if loading}
  <Page title="Progress"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>No such enrolment for this account.</p></Page>
{:else if error || !e}
  <Page title="Progress"><p role="alert">{error}</p></Page>
{:else}
  <Page title="Progress: {e.run.name}" scenarios="05, 06">
    <p>Status <strong>{e.status}</strong>. {done} of {items.length} items done. <a class="btn-main" href="/runs/{e.run.id}">Open the run</a></p>
    <progress max={items.length} value={done} aria-label="Items done"></progress>
    <Box title="Items">
      <ul class="space-y-1">
        {#each items as i (i.item_id)}
          <li class="flex flex-wrap items-center gap-2">
            <span><a class="underline" href="/runs/{e.run.id}/items/{i.item_id}">{i.title || i.item_id}</a>: {stateOf(i.item_id).replace('_', ' ')}</span>
            {#if e.status === 'enrolled' && stateOf(i.item_id) !== 'done'}
              <Button onclick={() => markDone(i.item_id)} disabled={busy || !canMark(i)}>Mark {i.title || i.item_id} done</Button>
              {#if !canMark(i)}<span class="text-sm">{unavailable(i)}</span>{/if}
            {/if}
          </li>
        {/each}
      </ul>
      <p class="text-sm">Progress moves forward only. Items that are not open yet cannot be marked done. The API checks access again when you update progress.</p>
    </Box>
    {#if e.status === 'enrolled'}
      <Box title="Mark this run complete">
        <p class="text-sm">You can mark it complete even with items unfinished.</p>
        {#if done < items.length}<Check label="Also mark the {items.length - done} unfinished items done" bind:checked={markAll} />{/if}
        <Button variant="primary" onclick={complete} disabled={busy}>Mark complete</Button>
      </Box>
    {/if}
    <Box title="Certificate">
      <p>Not issued. Certificates need a worker that no service runs yet.</p>
    </Box>
  </Page>
{/if}
