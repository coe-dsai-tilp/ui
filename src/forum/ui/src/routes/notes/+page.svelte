<script lang="ts">
  // /notes (ui.md, For handlers): internal notes the caller may read, with a
  // filter by subject, and "New note" that says who will read it. The audience
  // form is not designed yet (ui.md), so it is a plain text for now.
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import type { Thread } from '#lib/forum/types.ts';

  let notes: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let subject = $state('');
  let writing = $state(false);
  let n = $state({ run: '', audience: '', title: '', body: '' });
  let busy = $state(false);

  $effect(() => {
    if (!session.me) return;
    session.me.id;
    loading = true;
    api.list({ type: 'staff_note' })
      .then((t) => (notes = t))
      .catch((e) => (error = errorText(e)))
      .finally(() => (loading = false));
  });
  const shown = $derived(notes.filter((t) => !subject.trim() || (t.run?.short ?? '').includes(subject.trim()) || t.title.toLowerCase().includes(subject.trim().toLowerCase())));

  async function save(e: SubmitEvent) {
    e.preventDefault();
    if (!n.title.trim() || !n.body.trim() || !n.audience.trim() || busy) return void (error = 'Fill in who reads it, the title and the note.');
    busy = true;
    error = '';
    try {
      const t = await api.create({ type: 'staff_note', run: n.run.trim() || undefined, audience: n.audience.trim(), title: n.title.trim(), body: n.body.trim() });
      await goto(`/threads/${t.ref}`);
    } catch (err) {
      error = errorText(err);
    } finally {
      busy = false;
    }
  }
</script>

<Page title="Internal notes">
  {#if !session.me}
    <SignInNeeded />
  {:else}
    <p class="text-sm">Notes about a record, for staff only. A note can be edited for 5 minutes; after that a correction is a new reply.</p>
    <div class="flex flex-wrap items-end gap-2">
      <label class="block">
        <span class="mb-1.5 block text-[13px] font-semibold">Filter by subject</span>
        <input class="min-h-11 w-56 rounded-field border border-field bg-card px-3 text-[15px]" placeholder="Run code or title" bind:value={subject} />
      </label>
      {#if session.caps.create.includes('staff_note') && !writing}<span class="ml-auto"><Button variant="primary" onclick={() => (writing = true)}>New note</Button></span>{/if}
    </div>
    {#if writing}
      <form class="card space-y-3 rounded-card border border-warn/40 bg-warn-soft/60 p-4 md:p-5" onsubmit={save}>
        <h2 class="text-base font-bold">New internal note</h2>
        <Input label="About the Run (code, optional)" placeholder="b71-001" bind:value={n.run} />
        <Input label="Who reads it" placeholder="For example: the authors of this Run" bind:value={n.audience} />
        <Input label="Title" bind:value={n.title} />
        <Textarea label="Note" bind:value={n.body} />
        <p class="text-[13px] font-semibold text-warn">Only the people you name above, and staff who read notes, see this.</p>
        <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Save note</Button><Button onclick={() => (writing = false)}>Cancel</Button></div>
      </form>
    {/if}
    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">{#each shown as t (t.id)}<ThreadCard thread={t} showType={false} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">No notes you may read.</p></div>
    {/if}
  {/if}
</Page>
