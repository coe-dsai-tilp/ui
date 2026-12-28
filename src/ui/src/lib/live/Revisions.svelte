<script lang="ts">
  // GET /runs/{run}, GET /runs/{run}/revisions (newest first) and
  // GET /runs/{run}/schedule (api.md 5.5). Reading revisions needs run.write
  // or run.approve on the run; the API checks it. Fields the API leaves out
  // of a revision are not shown.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, all, get, latestRead, message } from '#lib/api/client.ts';
  import { isStaff, session } from '#lib/api/session.svelte.ts';
  import type { Revision, Run } from '#lib/api/schema.ts';

  type Rev = Pick<Revision, 'rev_no' | 'note' | 'item_ids'> & Partial<Omit<Revision, 'rev_no' | 'note' | 'item_ids'>>;
  type Slot = { starts_at: string | null; ends_at: string | null };

  let { id }: { id: string } = $props();
  let run: Run | null = $state(null);
  let revisions: Rev[] = $state([]);
  let schedule: Record<string, Slot> = $state({});
  let loading = $state(true);
  let error = $state('');
  let status = $state(0);

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const run_ = id;
    if (!session.me?.id) return;
    loading = true;
    error = '';
    status = 0;
    (async () => {
      try {
        const r = await get<Run>(`/runs/${encodeURIComponent(run_)}`);
        // A run with no revision yet has no schedule (the API answers 404).
        const [list, slots] = await Promise.all([
          all<Rev>(`/runs/${encodeURIComponent(r.id)}/revisions`),
          r.current_rev === null ? Promise.resolve({}) : get<Record<string, Slot>>(`/runs/${encodeURIComponent(r.id)}/schedule`)
        ]);
        if (!current()) return;
        run = r;
        revisions = list;
        schedule = slots ?? {};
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

  const slots = $derived(Object.entries(schedule).sort(([a], [b]) => a.localeCompare(b)));
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/runs/{id}/revisions">Sign in</a> to see this run's revisions.</p></Page>
{:else if !isStaff()}
  <Page title="403 forbidden"><p>This page is for staff who work on runs.</p></Page>
{:else if loading}
  <Page title="Revisions"><p>Loading...</p></Page>
{:else if status === 404}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if status === 403}
  <Page title="403 forbidden"><p>Revisions need run.write or run.approve on this run.</p></Page>
{:else if error}
  <Page title="Revisions"><p role="alert">{error}</p></Page>
{:else if run}
  <Page title="Revisions: {run.name}" scenarios="03, 04a">
    <p><a class="underline" href="/staff/runs">All runs</a> / <a class="underline" href="/staff/runs/{run.id}">{run.short}</a> / revisions</p>
    <Box title="History">
      <p>Current revision: {run.current_rev ?? 'none'}.</p>
      <Table caption="Revisions, newest first" head={['Rev', 'Note', 'Items', 'When', 'Source']}>
        {#each revisions as r (r.rev_no)}
          <tr>
            <td>{r.rev_no}{r.rev_no === run.current_rev ? ' (current)' : ''}</td>
            <td>{r.note}</td>
            <td><details><summary>{r.item_ids.length} items</summary><ul class="list-disc pl-5 text-sm">{#each r.item_ids as i (i)}<li>{i}</li>{/each}</ul></details></td>
            <td>{r.at ?? '-'}</td>
            <td class="break-all">{r.source_commit ? `${r.source_repo ?? ''} ${r.source_commit.slice(0, 12)}` : '-'}</td>
          </tr>
        {:else}
          <tr><td colspan="5">No revision yet.</td></tr>
        {/each}
      </Table>
    </Box>
    <Box title="Schedule of the current revision">
      {#if run.current_rev === null}
        <p>No revision yet, so no schedule.</p>
      {:else if slots.length}
        <Table caption="When each item opens and closes (IST)" head={['Item', 'Opens', 'Closes']}>
          {#each slots as [item, s] (item)}
            <tr><td>{item}</td><td>{s.starts_at ?? 'at the start'}</td><td>{s.ends_at ?? 'never'}</td></tr>
          {/each}
        </Table>
      {:else}
        <p>No item has its own dates. Every item follows the run's dates.</p>
      {/if}
    </Box>
    <p class="text-sm">Uploading a new revision and changing the schedule need the upload flow. They are not connected in this pass.</p>
  </Page>
{/if}
