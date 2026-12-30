<script lang="ts">
  // GET /runs?status= : the Runs the caller works on (api.md 5.4).
  import Page from '#lib/components/Page.svelte';
  import StatusBadge from '#lib/components/StatusBadge.svelte';
  import Box from '#lib/components/Box.svelte';
  import Select from '#lib/components/Select.svelte';
  import Table from '#lib/components/Table.svelte';
  import { all, message, latestRead } from '#lib/api/client.ts';
  import { isStaff, session } from '#lib/api/session.svelte.ts';
  import type { RunSummary } from '#lib/api/schema.ts';

  let status = $state('');
  let runs: RunSummary[] = $state([]);
  let loading = $state(true);
  let error = $state('');

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const s = status;
    if (!session.me || !isStaff()) return;
    loading = true;
    all<RunSummary>(s ? `/runs?status=${encodeURIComponent(s)}` : '/runs')
      .then((list) => {
        if (!current()) return;
        runs = list;
        error = '';
      })
      .catch((e) => { if (current()) error = message(e); })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/runs">Sign in</a> to manage runs.</p></Page>
{:else if !isStaff()}
  <Page title="403 forbidden"><p>This page is for staff who work on runs.</p></Page>
{:else}
  <Page title="Staff: runs" scenarios="04a, 12, 14">
    <Box title="All runs you work on">
      <Select label="Filter by status" options={['', 'draft', 'submitted', 'scheduled', 'enrolling', 'running', 'closed', 'archived', 'suspended']} bind:value={status} />
      {#if loading}
        <p>Loading...</p>
      {:else if error}
        <p role="alert">{error}</p>
      {:else}
        <Table caption="Runs you can manage" head={['Run', 'Course', 'Code', 'Status', 'Access', 'Rev']}>
          {#each runs as r (r.id)}
            <tr>
              <td><a class="underline" href="/staff/runs/{r.id}">{r.name}</a></td>
              <td>{r.course.title}</td><td>{r.short}</td><td><StatusBadge status={r.status} /></td><td>{r.access_mode}</td><td>{r.current_rev ?? '-'}</td>
            </tr>
          {:else}
            <tr><td colspan="6">No run{status ? ' has that status' : ''}.</td></tr>
          {/each}
        </Table>
      {/if}
    </Box>
    <p class="text-sm">Creating a run needs run.create at the course. It is not connected in this pass.</p>
  </Page>
{/if}
