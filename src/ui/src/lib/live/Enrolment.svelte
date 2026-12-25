<script lang="ts">
  // GET /enrolments/{id}, GET /enrolments/{id}/progress, GET /runs/{run}/items,
  // PUT /enrolments/{id}/progress/{item_id} and POST /enrolments/{id}/complete (api.md 5.7).
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import { ApiError, all, get, message, post, put } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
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

  async function refresh() {
    try {
      const got = await get<Enrolment>(`/enrolments/${encodeURIComponent(id)}`);
      const [list, done] = await Promise.all([all<OutlineItem>(`/runs/${got.run.id}/items`), all<Progress>(`/enrolments/${got.id}/progress`)]);
      e = got;
      items = list;
      progress = done;
      error = '';
      missing = false;
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) missing = true;
      else error = message(err);
    } finally {
      loading = false;
    }
  }

  $effect(() => {
    id;
    if (session.me) refresh();
  });

  const stateOf = (itemId: string) => progress.find((p) => p.item_id === itemId)?.state ?? 'not_started';
  const done = $derived(items.filter((i) => stateOf(i.item_id) === 'done').length);

  async function act(run: () => Promise<unknown>, ok: string) {
    if (busy) return;
    busy = true;
    try {
      await run();
      say(ok);
      await refresh();
    } catch (err) {
      say(message(err));
    } finally {
      busy = false;
    }
  }

  const markDone = (itemId: string) => act(() => put(`/enrolments/${e!.id}/progress/${encodeURIComponent(itemId)}`, { state: 'done' }), `${itemId} marked done.`);
  const complete = () => act(() => post(`/enrolments/${e!.id}/complete`, { mark_items_done: markAll }), 'Marked complete.');
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p>Sign in to view progress.</p></Page>
{:else if loading}
  <Page title="Progress"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>No such enrolment for this account.</p></Page>
{:else if error || !e}
  <Page title="Progress"><p role="alert">{error}</p></Page>
{:else}
  <Page title="Progress: {e.run.name}" scenarios="05, 06">
    <p>Status <strong>{e.status}</strong>. {done} of {items.length} items done. <a class="underline" href="/runs/{e.run.id}">Open the run</a></p>
    <progress max={items.length} value={done} aria-label="Items done"></progress>
    <Box title="Items">
      <ul class="space-y-1">
        {#each items as i (i.item_id)}
          <li class="flex flex-wrap items-center gap-2">
            <span>{i.title || i.item_id}: {stateOf(i.item_id).replace('_', ' ')}</span>
            {#if e.status === 'enrolled' && stateOf(i.item_id) !== 'done'}
              <Button onclick={() => markDone(i.item_id)} disabled={busy}>Mark {i.title || i.item_id} done</Button>
            {/if}
          </li>
        {/each}
      </ul>
      <p class="text-sm">Progress moves forward only. The API refuses an item that is not open yet, and says when it opens.</p>
    </Box>
    {#if e.status === 'enrolled'}
      <Box title="Mark this run complete">
        <p class="text-sm">You can mark it complete even with items unfinished.</p>
        {#if done < items.length}<Check label="Also mark the {items.length - done} unfinished items done" bind:checked={markAll} />{/if}
        <Button onclick={complete} disabled={busy}>Mark complete</Button>
      </Box>
    {/if}
    <Box title="Certificate">
      <p>Not issued. Certificates need a worker that no service runs yet.</p>
    </Box>
  </Page>
{/if}
