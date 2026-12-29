<script lang="ts">
  // GET /users/me/consents (the ledger and the state of each purpose),
  // POST /users/me/consents to allow or withdraw an optional purpose, and
  // POST /users/me/erasure {confirm_irreversible: true} (api.md 5.1). The
  // API asks for a recent sign-in before erasure; it answers 401
  // reauthentication-required otherwise, and the page says to sign in again.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, fieldErrors, get, latestRead, message, post } from '#lib/api/client.ts';
  import { load, session } from '#lib/api/session.svelte.ts';
  import type { Consent, ConsentState } from '#lib/api/schema.ts';

  let ledger: Consent[] = $state([]);
  // The ledger comes a page at a time; "Show older" reads the next one.
  let ledgerCursor: string | null = $state(null);
  let more = $state(false);
  let moreError = $state('');
  let states: ConsentState[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  // The calls still out, by purpose (or 'erasure'): each button waits for its own answer.
  let busy: Record<string, boolean> = $state({});
  let note: Record<string, string> = $state({});
  let failed: Record<string, string> = $state({});
  let first = $state(false);
  let second = $state(false);

  const reads = latestRead();
  // "Show older" has its own read, so it never cancels a refresh; a refresh cancels it.
  const olderReads = latestRead();
  async function refresh() {
    const current = reads.start();
    olderReads.invalidate();
    loading = true;
    more = false;
    moreError = '';
    try {
      const reply = await get<{ items: Consent[]; state: ConsentState[]; next_cursor: string | null }>('/users/me/consents');
      if (!current()) return;
      ledger = reply.items;
      ledgerCursor = reply.next_cursor;
      states = reply.state;
      error = '';
    } catch (e) {
      if (current()) error = message(e);
    } finally {
      if (current()) loading = false;
    }
  }
  $effect(() => {
    if (!session.me?.id) return;
    refresh();
    return () => { reads.invalidate(); olderReads.invalidate(); };
  });

  async function older() {
    if (!ledgerCursor || more || loading) return;
    const current = olderReads.start();
    more = true;
    moreError = '';
    try {
      const reply = await get<{ items: Consent[]; next_cursor: string | null }>(`/users/me/consents?cursor=${encodeURIComponent(ledgerCursor)}`);
      if (!current()) return;
      const have = new Set(ledger.map((c) => c.id));
      ledger = [...ledger, ...reply.items.filter((c) => !have.has(c.id))];
      ledgerCursor = reply.next_cursor;
    } catch (e) {
      if (current()) moreError = message(e);
    } finally {
      if (current()) more = false;
    }
  }

  const optional = $derived(states.filter((s) => !s.required));
  const pending = $derived(session.me?.status === 'erasure_pending');

  async function change(s: ConsentState, action: 'grant' | 'withdraw') {
    if (busy[s.purpose]) return;
    busy = { ...busy, [s.purpose]: true };
    note = {};
    failed = {};
    try {
      await post('/users/me/consents', { purpose: s.purpose, action, notice_version: s.current_notice.notice_version, notice_sha256: s.current_notice.notice_sha256 });
      note = { [s.purpose]: action === 'grant' ? `Recorded: ${s.purpose} allowed.` : `Recorded: ${s.purpose} withdrawn.` };
      await refresh();
    } catch (e) {
      failed = { [s.purpose]: message(e) };
    } finally {
      const { [s.purpose]: _, ...rest } = busy;
      busy = rest;
    }
  }

  async function erase() {
    if (!first || !second) return;
    if (busy.erasure) return;
    busy = { ...busy, erasure: true };
    failed = {};
    try {
      await post('/users/me/erasure', { confirm_irreversible: true });
      // The account is now erasure_pending; read it again for the header and this page.
      await load();
    } catch (e) {
      if (e instanceof ApiError && e.type === 'reauthentication-required') failed = { erasure: 'For safety the API needs a recent sign-in. Sign out, sign in again and retry within 5 minutes.' };
      else failed = { erasure: fieldErrors(e).confirm_irreversible ?? message(e) };
    } finally {
      const { erasure: _, ...rest } = busy;
      busy = rest;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/me/privacy">Sign in</a> to see your privacy choices.</p></Page>
{:else}
  <Page title="Privacy" scenarios="08">
    {#if loading && !states.length}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      <Box title="Your consents">
        <Table caption="Consent history, from the API's ledger" head={['Purpose', 'Action', 'When', 'Notice']}>
          {#each ledger as c (c.id)}
            <tr><td>{c.purpose}</td><td>{c.action}</td><td>{c.recorded_at}</td><td class="break-all">{c.notice_version}</td></tr>
          {:else}
            <tr><td colspan="4">No consent recorded yet.</td></tr>
          {/each}
        </Table>
        {#if ledgerCursor}<Button onclick={older} disabled={more}>{more ? 'Loading...' : 'Show older consents'}</Button>{/if}
        {#if moreError}<p class="text-sm" role="alert">{moreError}</p>{/if}
        {#each optional as s (s.purpose)}
          <p>{s.purpose}: {s.granted ? 'allowed' : 'not allowed'}.</p>
          <Button onclick={() => change(s, s.granted ? 'withdraw' : 'grant')} disabled={!!busy[s.purpose] || pending}>{s.granted ? `Withdraw ${s.purpose}` : `Allow ${s.purpose}`}</Button>
          {#if note[s.purpose]}<p class="text-sm" role="status">{note[s.purpose]}</p>{/if}
          {#if failed[s.purpose]}<p class="text-sm" role="alert">{failed[s.purpose]}</p>{/if}
        {/each}
        <p class="text-sm">Withdrawing platform use is the same as deleting your account, below.</p>
      </Box>
      <Box title="Delete my account">
        {#if pending}
          <p>Erasure is pending. Your account is suspended and will be erased after the grace period.</p>
          <p class="text-sm">You cannot stop it yourself. Only a platform administrator can, within the grace period. To ask, write to the privacy officer.</p>
        {:else}
          <ul class="list-disc pl-5 text-sm">
            <li>Erased: profile, preferences, progress, forum authorship. Your display name becomes "erased user".</li>
            <li>Kept: certificate serial and signature, and audit records for the legal period.</li>
            <li>It happens after a grace period. You cannot cancel it from your account.</li>
          </ul>
          <Check label="I want my account and personal data erased" bind:checked={first} />
          {#if first}<Check label="I understand this is irreversible and I cannot cancel it" bind:checked={second} />{/if}
          <Button disabled={!first || !second || !!busy.erasure} onclick={erase}>Delete my account</Button>
          {#if failed.erasure}<p class="text-sm" role="alert">{failed.erasure}</p>{/if}
        {/if}
      </Box>
    {/if}
  </Page>
{/if}
