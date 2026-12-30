<script lang="ts">
  // GET /users/me/notices, newest first, and POST /users/me/notices/{id}/read (api.md 5.1).
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import { all, message, latestRead, post } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Notice } from '#lib/api/schema.ts';

  let list: Notice[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let busy: Record<string, boolean> = $state({});
  let failed: Record<string, string> = $state({});

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    if (!session.me) return;
    loading = true;
    all<Notice>('/users/me/notices')
      .then((items) => {
        if (!current()) return;
        list = items;
        error = '';
      })
      .catch((e) => { if (current()) error = message(e); })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  async function markRead(n: Notice) {
    if (busy[n.id]) return;
    busy = { ...busy, [n.id]: true };
    failed = { ...failed, [n.id]: '' };
    try {
      await post(`/users/me/notices/${encodeURIComponent(n.id)}/read`);
      list = list.map((x) => (x.id === n.id ? { ...x, read_at: x.read_at ?? new Date().toISOString() } : x));
    } catch (e) {
      failed = { ...failed, [n.id]: message(e) };
    } finally {
      const { [n.id]: _, ...rest } = busy;
      busy = rest;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/me/notices">Sign in</a> to read your notices.</p></Page>
{:else}
  <Page title="Notices" scenarios="09, 12">
    {#if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      {#each list as n (n.id)}
        <Box title="{n.kind}{n.read_at ? '' : ' (unread)'}">
          <p>{n.text}</p>
          <p class="text-sm">{n.created_at}</p>
          {#if !n.read_at}<Button onclick={() => markRead(n)} disabled={!!busy[n.id]}>Mark as read</Button>{/if}
          {#if failed[n.id]}<p role="alert" class="text-sm">{failed[n.id]}</p>{/if}
        </Box>
      {:else}
        <p>No notices.</p>
      {/each}
    {/if}
  </Page>
{/if}
