<script lang="ts">
  // /runs/{run}/discussions (ui.md, Screens): the discussions of one Run, a search,
  // and "New discussion" only if GET /me/capabilities?run= allows it.
  import { page } from '$app/state';
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText, PLATFORM } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { noCaps, type Caps, type RunRef, type Thread } from '#lib/forum/types.ts';

  const short = $derived(page.params.run ?? '');
  let run: RunRef = $state({ id: '' });
  let caps: Caps = $state(noCaps());
  let threads: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  let searched = $state('');
  let writing = $state(false);
  let title = $state('');
  let body = $state('');
  let errs = $state({ title: '', body: '' });
  let busy = $state(false);

  // Only the newest read fills the list: an older search, or another Run, that
  // answers later is dropped.
  let seq = 0;
  async function load() {
    const n = ++seq;
    loading = true;
    error = '';
    try {
      const [r, c, t] = await Promise.all([api.runName({ id: short, short }), api.caps(short), api.list({ type: 'discussion', run: short, q: searched })]);
      if (n !== seq) return;
      run = r;
      caps = c;
      threads = t;
    } catch (e) {
      if (n !== seq) return;
      error = errorText(e);
      threads = [];
    } finally {
      if (n === seq) loading = false;
    }
  }
  $effect(() => {
    if (!session.me) return;
    session.me.id;
    short;
    load();
  });

  async function post(e: SubmitEvent) {
    e.preventDefault();
    errs = { title: title.trim() ? '' : 'Write a title.', body: body.trim() ? '' : 'Write what you want to discuss.' };
    if (errs.title || errs.body || busy) return;
    busy = true;
    try {
      const t = await api.create({ type: 'discussion', run: short, title: title.trim(), body: body.trim() });
      await goto(`/threads/${t.ref}`);
    } catch (err) {
      error = errorText(err);
    } finally {
      busy = false;
    }
  }
</script>

<Page title="Discussions">
  {#if !session.me}
    <SignInNeeded />
  {:else}
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <p class="font-mono text-xs text-muted">{short}</p>
        <p class="font-bold">{run.name ?? short}</p>
        <a class="text-sm underline" href="{PLATFORM}/runs/{short}">Open the Run</a>
      </div>
      {#if caps.create.includes('discussion') && !writing}
        <Button variant="primary" onclick={() => (writing = true)}>New discussion</Button>
      {/if}
    </div>

    {#if writing}
      <form class="card space-y-3 rounded-card border border-line bg-card p-4 shadow-card md:p-5" onsubmit={post}>
        <h2 class="text-base font-bold">New discussion</h2>
        <p class="text-[13px] text-muted">The learners and staff of this Run will see it, with your display name.</p>
        <Input label="Title" maxlength={200} error={errs.title} oninput={() => (errs.title = '')} bind:value={title} />
        <Textarea label="Message" maxlength={10000} error={errs.body} oninput={() => (errs.body = '')} bind:value={body} />
        <div class="flex flex-wrap gap-2">
          <Button variant="primary" type="submit" disabled={busy}>Post</Button>
          <Button onclick={() => (writing = false)}>Cancel</Button>
        </div>
      </form>
    {/if}

    <form class="flex gap-2" role="search" onsubmit={(e) => { e.preventDefault(); searched = q; load(); }}>
      <label class="sr-only" for="dq">Search the discussions</label>
      <input id="dq" type="search" class="min-h-11 min-w-0 flex-1 rounded-field border border-field bg-card px-3.5 text-[15px] placeholder:text-muted" placeholder="Search the discussions" bind:value={q} />
      <button class="btn-ghost" type="submit">Search</button>
    </form>

    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if threads.length}
      <ul class="space-y-3">{#each threads as t (t.id)}<ThreadCard thread={t} showType={false} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card">
        <p class="font-semibold">{searched ? `No discussions match "${searched}".` : 'No discussions to show.'}</p>
        <p class="mt-1 text-sm text-muted">Only the learners and staff of this Run see its discussions.</p>
      </div>
    {/if}
  {/if}
</Page>
