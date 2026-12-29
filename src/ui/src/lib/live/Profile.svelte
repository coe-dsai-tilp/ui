<script lang="ts">
  // GET /users/me (with its ETag) and PATCH /users/me as a JSON Merge Patch
  // with If-Match (api.md 5.1): the display name and the accessibility needs
  // in meta. Identity fields are shown, not edited here.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import Input from '#lib/components/Input.svelte';
  import { ApiError, fieldErrors, latestRead, message, request } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { User } from '#lib/api/schema.ts';
  import type { UserNext } from '#lib/api/pending.ts';

  type Me = User & Partial<UserNext>;
  let me: Me | null = $state(null);
  let etag: string | null = $state(null);
  let loading = $state(true);
  let error = $state('');
  let busy = $state(false);
  let shown = $state('');
  let extraTime = $state(false);
  let textOnly = $state(false);
  let errors: Record<string, string> = $state({});
  let saved: Record<string, string> = $state({});

  // Saving one box refills only that box, so a tick not saved yet in the other
  // box stays as the user left it.
  function fill(u: Me, part: 'all' | 'name' | 'access' = 'all') {
    me = u;
    if (part !== 'access') shown = u.display_name ?? '';
    if (part !== 'name') {
      extraTime = !!u.meta?.extra_time;
      textOnly = !!u.meta?.text_only;
    }
  }

  const reads = latestRead();
  async function refresh() {
    const current = reads.start();
    loading = true;
    try {
      const reply = await request<Me>('GET', '/users/me');
      if (!current()) return;
      fill(reply.data);
      etag = reply.etag;
      error = '';
    } catch (e) {
      if (current()) error = message(e);
    } finally {
      if (current()) loading = false;
    }
  }
  // Load again only when another user signs in: saving the name updates
  // session.me, and that must not reload the form (it would drop unsaved ticks).
  const uid = $derived(session.me?.id);
  $effect(() => {
    if (!uid) return;
    refresh();
    return () => reads.invalidate();
  });

  async function save(box: string, patch: Record<string, unknown>) {
    if (!etag) return;
    busy = true;
    errors = {};
    saved = {};
    const sent = { shown, extraTime, textOnly };
    try {
      const reply = await request<Me>('PATCH', '/users/me', { body: patch, ifMatch: etag, mergePatch: true });
      // Refill the saved box, field by field: a field changed while the save was
      // out keeps what the user typed or ticked; the others show the saved value.
      me = reply.data;
      const part = box === 'name' || box === 'access' ? box : 'all';
      if (part !== 'access' && shown === sent.shown) shown = reply.data.display_name ?? '';
      if (part !== 'name') {
        if (extraTime === sent.extraTime) extraTime = !!reply.data.meta?.extra_time;
        if (textOnly === sent.textOnly) textOnly = !!reply.data.meta?.text_only;
      }
      etag = reply.etag;
      // The header shows the display name, so keep the session in step.
      if (session.me) session.me = { ...session.me, display_name: reply.data.display_name, meta: reply.data.meta };
      saved = { [box]: 'Saved.' };
    } catch (e) {
      errors = fieldErrors(e);
      if (e instanceof ApiError && e.type === 'precondition-failed') {
        errors = { [box]: 'Your profile changed in another tab. It has been reloaded; check it and save again.' };
        await refresh();
      } else if (!Object.keys(errors).length) {
        errors = { [box]: message(e) };
      }
    } finally {
      busy = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/me/profile">Sign in</a> to see your profile.</p></Page>
{:else}
  <Page title="Profile" scenarios="02, 06, 10">
    {#if loading && !me}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else if me}
      <Box title="Display name">
        <p class="text-sm">Shown to other learners and staff. It cannot be empty.</p>
        <Input label="Display name" bind:value={shown} error={errors.display_name ?? errors.name} />
        <Button onclick={() => save('name', { display_name: shown.trim() })} disabled={busy}>Save name</Button>
        {#if saved.name}<p class="text-sm" role="status">{saved.name}</p>{/if}
      </Box>
      <Box title="Identity (locked)">
        <dl class="grid grid-cols-[max-content_1fr] gap-x-4">
          <dt>Legal name</dt><dd>{me.legal_name ?? 'not set'}</dd>
          <dt>Date of birth</dt><dd>{me.date_of_birth ?? 'not set'}</dd>
          <dt>Email</dt><dd>{me.email}</dd>
          {#if me.is_minor}<dt>Guardian's email</dt><dd>{me.guardian_email ?? 'not set'}</dd>{/if}
        </dl>
        <p class="text-sm">Wrong? Ask a platform administrator for a correction, with evidence.</p>
      </Box>
      <Box title="Accessibility">
        <Check label="I need extra time on timed items" bind:checked={extraTime} />
        <Check label="Prefer text only and audio-only downloads" bind:checked={textOnly} />
        <p class="text-sm">Used only to deliver the service. Erased with your account.</p>
        <Button onclick={() => save('access', { meta: { extra_time: extraTime, text_only: textOnly } })} disabled={busy}>Save</Button>
        {#if errors.access ?? errors.meta}<p class="text-sm" role="alert">{errors.access ?? errors.meta}</p>{/if}
        {#if saved.access}<p class="text-sm" role="status">{saved.access}</p>{/if}
      </Box>
      <Box title="Institution verification (future)">
        <p class="text-sm">Today the check is your email address. Linking to an HEI is not built.</p>
      </Box>
    {/if}
  </Page>
{/if}
