<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Select from '#lib/components/Select.svelte';
  import Guard from '#lib/components/Guard.svelte';
  import { can, correctIdentity, db, toggleUserSuspension } from '#lib/stub/db.svelte.ts';

  let id = $state('learner');
  let reason = $state('');
  let why = $state('');
  // One message per field, tied to its input (scenario 10, audit U22).
  let errors: Record<string, string> = $state({});
  let name = $state('');
  const user = $derived(db.users[id]);

  // POST /users/{id}/suspend, /unsuspend
  function toggle() {
    // The error is tied to the Reason field (audit U22); the store action audits and notifies (audit U38).
    errors = reason.trim() ? {} : { reason: 'A reason is required.' };
    if (toggleUserSuspension(id, reason)) reason = '';
  }
  // POST /users/{id}/identity-correction. Needs user.correct_identity and its own reason (api.md 5.1, audit U5).
  function correct() {
    errors = { ...(name.trim() ? {} : { name: 'Enter the new legal name.' }), ...(why.trim() ? {} : { why: 'A reason is required.' }) };
    const ok = !errors.name && !errors.why;
    correctIdentity(user, name, why);
    // Clear the boxes only after a correction is made, so a missing reason keeps the typed name.
    if (ok) why = name = '';
  }

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveAdminUsers from '#lib/live/AdminUsers.svelte';
</script>

{#if live}
  <LiveAdminUsers />
{:else}


<Page title="Users" scenarios="02, 08, 09">
  <Guard need="user.read">
    <Select label="User" options={Object.keys(db.users)} bind:value={id} />
    <Box title="{user.display_name} ({user.legal_name ?? 'no legal name yet'})">
      <dl class="grid grid-cols-[max-content_1fr] gap-x-4 text-sm">
        <dt>Email</dt><dd>{user.email}</dd>
        <dt>Born</dt><dd>{user.date_of_birth ?? 'not set'}{user.is_minor ? ' (minor)' : ''}</dd>
        {#if user.is_minor}<dt>Guardian</dt><dd>{user.guardian_email}</dd>{/if}
        <dt>Status</dt><dd>{user.status}</dd>
      </dl>
      {#if user.status === 'erasure_pending'}<p class="text-sm">Erasure pending. It can be stopped only within the grace period, by hand (docs/sop-erasure-cancel.md).</p>{/if}
    </Box>
    {#if can('user.suspend')}
      <Box title="Suspend or unsuspend">
        <Input label="Reason" bind:value={reason} error={errors.reason} />
        <Button onclick={toggle}>{user.status === 'suspended' ? 'Unsuspend' : 'Suspend'}</Button>
      </Box>
    {/if}
    {#if can('user.correct_identity')}
      <Box title="Correct locked identity">
        <Input label="New legal name" bind:value={name} error={errors.name} />
        <Input label="Reason for the correction" bind:value={why} error={errors.why} />
        <Button onclick={correct}>Correct</Button>
      </Box>
    {/if}
  </Guard>
</Page>
{/if}
