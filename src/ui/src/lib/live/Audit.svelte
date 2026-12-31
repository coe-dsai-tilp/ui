<script lang="ts">
  // GET /audit-events?action=, newest first, a page at a time (api.md 5.9).
  // audit.read is needed; the API checks it. Actors are shown by id: names
  // need user.read, which a log auditor does not hold.
  import Page from '#lib/components/Page.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, fieldErrors, get, latestRead, message } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { AuditEvent } from '#lib/api/schema.ts';

  type Page_ = { items: AuditEvent[]; next_cursor: string | null };

  let action = $state('');
  let applied = $state('');
  // Each Filter press reads again, even with the same text, so a failed read can be retried.
  let asks = $state(0);
  let list: AuditEvent[] = $state([]);
  let cursor: string | null = $state(null);
  let loading = $state(true);
  let more = $state(false);
  // A failed Load more: said beside the button, and the events read so far stay.
  let moreError = $state('');
  let error = $state('');
  let filterError = $state('');
  let forbidden = $state(false);

  // No limit is sent: the API's default page fits under any page_size_max
  // setting, and "Load more" fetches the rest.
  const path = (a: string, c: string | null) => {
    const q = new URLSearchParams();
    if (a) q.set('action', a);
    if (c) q.set('cursor', c);
    return `/audit-events?${q}`;
  };
  const actor = (e: AuditEvent) => (!e.actor ? 'system' : e.actor.id === session.me?.id ? 'you' : e.actor.id);

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const a = applied;
    void asks;
    if (!session.me?.id) return;
    loading = true;
    // A "Load more" still out belongs to the old filter: its answer is dropped.
    more = false;
    moreError = '';
    forbidden = false;
    filterError = '';
    get<Page_>(path(a, null))
      .then((reply) => {
        if (!current()) return;
        list = reply.items;
        cursor = reply.next_cursor;
        error = '';
      })
      .catch((e) => {
        if (!current()) return;
        list = [];
        cursor = null;
        if (e instanceof ApiError && e.status === 403) forbidden = true;
        else if (e instanceof ApiError && e.status === 422) filterError = fieldErrors(e).action ?? message(e);
        else error = message(e);
      })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  async function loadMore() {
    if (!cursor || more) return;
    const current = reads.start();
    more = true;
    moreError = '';
    try {
      const reply = await get<Page_>(path(applied, cursor));
      if (!current()) return;
      list = [...list, ...reply.items];
      cursor = reply.next_cursor;
    } catch (e) {
      // Keep the events and the cursor, so Load more can be pressed again.
      if (current()) moreError = `Could not load more events: ${message(e)}`;
    } finally {
      if (current()) more = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/admin/audit">Sign in</a> to read the audit log.</p></Page>
{:else if forbidden}
  <Page title="403 forbidden"><p>The audit log needs audit.read, held by log auditors.</p></Page>
{:else}
  <Page title="Audit events" scenarios="09, 12">
    <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); applied = action.trim(); asks++; }}>
      <Input label="Filter by action, for example run.approve" type="search" bind:value={action} error={filterError} />
      <Button type="submit">Filter</Button>
    </form>
    {#if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      <Table caption="Audit events, newest first" head={['When (IST)', 'Action', 'Actor', 'Object', 'IP', 'Detail']}>
        {#each list as e (e.id)}
          <tr><td>{e.occurred_at}</td><td>{e.action}</td><td>{actor(e)}</td><td>{e.object?.type ?? '-'}</td><td>{e.client_ip ?? '-'}</td><td class="break-all">{JSON.stringify(e.detail)}</td></tr>
        {:else}
          <tr><td colspan="6">No events{applied ? ` with action ${applied}` : ''}.</td></tr>
        {/each}
      </Table>
      {#if cursor}<Button onclick={loadMore} disabled={more}>{more ? 'Loading...' : moreError ? 'Try again' : 'Load more'}</Button>{/if}
      {#if moreError}<p class="text-sm" role="alert">{moreError}</p>{/if}
    {/if}
  </Page>
{/if}
