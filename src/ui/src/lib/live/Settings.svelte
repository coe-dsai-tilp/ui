<script lang="ts">
  // GET /settings, then GET /settings/{key} for its ETag and PUT /settings/{key}
  // with If-Match (api.md 5.9). setting.update at platform scope is needed to
  // read or change them; the API checks it and validates each value.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import { ApiError, fieldErrors, get, latestRead, message, request } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Setting } from '#lib/api/schema.ts';

  let list: Setting[] = $state([]);
  let text: Record<string, string> = $state({});
  let loading = $state(true);
  let error = $state('');
  let forbidden = $state(false);
  let busy: Record<string, boolean> = $state({});
  let errors: Record<string, string> = $state({});
  let saved: Record<string, string> = $state({});

  const show = (v: unknown) => JSON.stringify(v);

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    if (!session.me?.id) return;
    loading = true;
    forbidden = false;
    get<{ items: Setting[] }>('/settings')
      .then((reply) => {
        if (!current()) return;
        list = reply.items;
        text = Object.fromEntries(reply.items.map((s) => [s.key, show(s.value)]));
        error = '';
      })
      .catch((e) => {
        if (!current()) return;
        if (e instanceof ApiError && e.status === 403) forbidden = true;
        else error = message(e);
      })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  async function save(key: string) {
    // What is in the box now: the value that is saved.
    const typed = text[key];
    let value: unknown;
    try {
      value = JSON.parse(typed);
    } catch {
      errors = { ...errors, [key]: 'Enter a JSON value, for example "P7D" or 2147483648.' };
      return;
    }
    if (busy[key]) return;
    busy = { ...busy, [key]: true };
    errors = { ...errors, [key]: '' };
    saved = {};
    try {
      // The list has no ETags, so read this setting first and check that it is
      // still the version on screen (its updated_at). If someone changed it since
      // the page loaded, show theirs instead of writing over it. The API still
      // refuses the write (412) if it changes between this read and the PUT.
      const cur = await request<Setting>('GET', `/settings/${encodeURIComponent(key)}`);
      const onScreen = list.find((s) => s.key === key);
      if (onScreen && cur.data.updated_at !== onScreen.updated_at) {
        list = list.map((s) => (s.key === key ? cur.data : s));
        // Show theirs, unless the box was edited again meanwhile; then keep the edit.
        if (text[key] === typed) text = { ...text, [key]: show(cur.data.value) };
        errors = { ...errors, [key]: `Someone changed this setting after the page loaded, to ${show(cur.data.value)}. Check it and save again.` };
        return;
      }
      const reply = await request<Setting>('PUT', `/settings/${encodeURIComponent(key)}`, { body: { value }, ifMatch: cur.etag ?? undefined });
      list = list.map((s) => (s.key === key ? reply.data : s));
      // Show the saved value, unless the box was edited again while the call ran.
      if (text[key] === typed) text = { ...text, [key]: show(reply.data.value) };
      saved = { [key]: 'Saved and audited.' };
    } catch (e) {
      const f = fieldErrors(e);
      errors = { ...errors, [key]: f.value ?? message(e) };
    } finally {
      const { [key]: _, ...rest } = busy;
      busy = rest;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/admin/settings">Sign in</a> to manage platform settings.</p></Page>
{:else if forbidden}
  <Page title="403 forbidden"><p>Platform settings need setting.update at platform scope.</p></Page>
{:else}
  <Page title="Platform settings" scenarios="02, 04a">
    {#if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      {#each list as s (s.key)}
        <Box title={s.key}>
          <Input label="Value (JSON)" bind:value={text[s.key]} error={errors[s.key]} />
          <Button onclick={() => save(s.key)} disabled={!!busy[s.key]}>Save</Button>
          <p class="text-sm">Last changed {s.updated_at}.</p>
          {#if saved[s.key]}<p class="text-sm" role="status">{saved[s.key]}</p>{/if}
        </Box>
      {:else}
        <p>No settings are stored.</p>
      {/each}
    {/if}
  </Page>
{/if}
