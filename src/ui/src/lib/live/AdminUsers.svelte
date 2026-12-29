<script lang="ts">
  // POST /users/search {email} finds a User; GET /users/{id} reads them (user.read);
  // POST /users/{id}/suspend and /unsuspend with a reason (user.suspend);
  // POST /users/{id}/identity-correction with a reason (user.correct_identity,
  // and a recent sign-in) (api.md 5.1). The API checks each permission.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import { ApiError, fieldErrors, get, message, post } from '#lib/api/client.ts';
  import { holds, session } from '#lib/api/session.svelte.ts';
  import type { User } from '#lib/api/schema.ts';
  import type { UserNext } from '#lib/api/pending.ts';

  type Other = User & Partial<UserNext>;
  let email = $state('');
  let user: Other | null = $state(null);
  let busy = $state(false);
  // A suspend, unsuspend or correction is out: the email box is locked until its
  // answer comes, so the answer is always shown for the user it was for.
  let acting = $state(false);
  let errors: Record<string, string> = $state({});
  let note = $state('');
  let reason = $state('');
  let name = $state('');
  let why = $state('');
  // The email the shown user was found for. Typing another email hides that user,
  // so an action never goes to someone found for an earlier email.
  let foundFor = $state('');
  let lookups = 0;
  $effect(() => {
    if (user && email.trim() !== foundFor) user = null;
  });

  async function find() {
    errors = {};
    note = '';
    user = null;
    // Text typed for the previous user is not carried over to the next one.
    reason = name = why = '';
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      errors = { email: 'Enter the exact email address.' };
      return;
    }
    // Kept before the calls: an answer for an email no longer in the box, or for an
    // older Find, is dropped, so the user shown is always the one the box names.
    const asked = email.trim();
    const n = ++lookups;
    const current = () => n === lookups && email.trim() === asked;
    busy = true;
    try {
      const hit = await post<{ id: string }>('/users/search', { email: asked });
      if (!current()) return;
      const u = await get<Other>(`/users/${encodeURIComponent(hit.id)}`);
      if (!current()) return;
      user = u;
      foundFor = asked;
    } catch (e) {
      if (!current()) return;
      errors = { email: e instanceof ApiError && e.status === 404 ? 'No user has that email.' : (fieldErrors(e).email ?? message(e)) };
    } finally {
      if (n === lookups) busy = false;
    }
  }

  async function toggle() {
    if (!user) return;
    errors = {};
    note = '';
    if (!reason.trim()) {
      errors = { reason: 'A reason is required.' };
      return;
    }
    const action = user.status === 'suspended' ? 'unsuspend' : 'suspend';
    busy = true;
    acting = true;
    try {
      const done = await post<Other>(`/users/${encodeURIComponent(user.id)}/${action}`, { reason: reason.trim() });
      // Show the answer only if the box still names this user.
      if (email.trim() === foundFor) user = done;
      note = action === 'suspend' ? 'Suspended. The user is told by a notice.' : 'Unsuspended.';
      reason = '';
    } catch (e) {
      errors = { reason: fieldErrors(e).reason ?? message(e) };
    } finally {
      busy = false;
      acting = false;
    }
  }

  async function correct() {
    if (!user) return;
    errors = { ...(name.trim() ? {} : { name: 'Enter the new legal name.' }), ...(why.trim() ? {} : { why: 'A reason is required.' }) };
    note = '';
    if (errors.name || errors.why) return;
    busy = true;
    acting = true;
    try {
      const done = await post<Other>(`/users/${encodeURIComponent(user.id)}/identity-correction`, { reason: why.trim(), legal_name: name.trim() });
      // Show the answer only if the box still names this user.
      if (email.trim() === foundFor) user = done;
      note = 'Identity corrected and audited.';
      name = why = '';
    } catch (e) {
      const f = fieldErrors(e);
      errors = e instanceof ApiError && e.type === 'reauthentication-required'
        ? { why: 'The API needs a recent sign-in for this. Sign out, sign in again and retry within 5 minutes.' }
        : { name: f.legal_name ?? '', why: f.reason ?? (f.legal_name ? '' : message(e)) };
    } finally {
      busy = false;
      acting = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/admin/users">Sign in</a> to manage users.</p></Page>
{:else if !holds('user.read')}
  <Page title="403 forbidden"><p>Reading other users needs user.read.</p></Page>
{:else}
  <Page title="Users" scenarios="02, 08, 09">
    <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); find(); }}>
      <Input label="User's exact email" type="email" bind:value={email} error={errors.email} disabled={acting} />
      <Button type="submit" disabled={busy}>Find</Button>
    </form>
    {#if user}
      <Box title="{user.display_name ?? user.email} ({user.legal_name ?? 'no legal name yet'})">
        <dl class="grid grid-cols-[max-content_1fr] gap-x-4 text-sm">
          <dt>Email</dt><dd>{user.email}</dd>
          <dt>Born</dt><dd>{user.date_of_birth ?? 'not set'}{user.is_minor ? ' (minor)' : ''}</dd>
          {#if user.is_minor}<dt>Guardian</dt><dd>{user.guardian_email ?? 'not set'}</dd>{/if}
          <dt>Status</dt><dd>{user.status}</dd>
        </dl>
        {#if user.status === 'erasure_pending'}<p class="text-sm">Erasure pending. It can be stopped only within the grace period, by hand (docs/sop-erasure-cancel.md).</p>{/if}
      </Box>
      {#if note}<p class="text-sm" role="status">{note}</p>{/if}
      {#if user.id !== session.me.id && (user.status === 'active' || user.status === 'suspended')}
        <Box title="Suspend or unsuspend">
          <Input label="Reason" bind:value={reason} error={errors.reason} />
          <Button onclick={toggle} disabled={busy}>{user.status === 'suspended' ? 'Unsuspend' : 'Suspend'}</Button>
        </Box>
      {/if}
      <Box title="Correct locked identity">
        <Input label="New legal name" bind:value={name} error={errors.name} />
        <Input label="Reason for the correction" bind:value={why} error={errors.why} />
        <Button onclick={correct} disabled={busy}>Correct</Button>
      </Box>
    {/if}
  </Page>
{/if}
