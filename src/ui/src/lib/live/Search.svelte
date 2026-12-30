<script lang="ts">
  // POST /api/v1/search of the search service (search repo, docs/api.md).
  // The service decides who finds what; this page only asks and shows the answer.
  // Mobile first: learners search from their phones.
  import Page from '#lib/components/Page.svelte';
  import { all, latestRead } from '#lib/api/client.ts';
  import { activeUser, isStaff, session } from '#lib/api/session.svelte.ts';
  import { anchorLabel, checkQuestion, MAX_QUESTION, mockSearch, searchError, searchLessons, type SearchItem } from '#lib/api/search.ts';
  import type { Enrolment, RunRef } from '#lib/api/schema.ts';

  let q = $state('');
  let asked = $state('');
  let inRun = $state('');
  let items: SearchItem[] = $state([]);
  let searched = $state(false);
  let loading = $state(false);
  let error = $state('');
  let fieldError = $state('');
  let runs: RunRef[] = $state([]);

  const reads = latestRead();
  const runReads = latestRead();
  const who = $derived(session.me ? (session.me.display_name ?? session.me.email) : 'a visitor');
  const count = $derived([...q.trim()].length);

  // A new account sees different lessons, so the old answer is dropped.
  $effect(() => {
    session.me?.id;
    reads.invalidate();
    items = [];
    searched = false;
    error = '';
    loading = false;
    inRun = '';
    runs = [];
    if (session.me && activeUser()) loadRuns();
    return () => runReads.invalidate();
  });

  // The runs a signed-in learner can search in one at a time (filter.run).
  // If this list does not load, search still works over all runs.
  async function loadRuns() {
    const current = runReads.start();
    try {
      const list = await all<Enrolment>('/users/me/enrolments');
      if (!current()) return;
      const byId = new Map<string, RunRef>();
      for (const e of list) if (e.run) byId.set(e.run.id, e.run);
      runs = [...byId.values()];
    } catch {
      if (current()) runs = [];
    }
  }

  async function run(e: SubmitEvent) {
    e.preventDefault();
    fieldError = checkQuestion(q);
    if (fieldError) return;
    const current = reads.start();
    loading = true;
    error = '';
    asked = q.trim();
    try {
      const reply = await searchLessons(q, { signedIn: !!session.me, staff: isStaff() }, 10, inRun);
      if (!current()) return;
      items = reply.items;
      searched = true;
    } catch (err) {
      if (!current()) return;
      // On any error nothing is shown, not even earlier results.
      items = [];
      searched = false;
      error = searchError(err);
    } finally {
      if (current()) loading = false;
    }
  }

  const kinds: Record<string, string> = { pdf: 'PDF', slides: 'Slides', video: 'Video', sheet: 'Sheet' };
  const kindName = (k: string) => kinds[k] ?? k;
</script>

<Page title="Search lessons">
  <p class="text-sm">Searches inside lessons. You are searching as <strong>{who}</strong>, so you find only the lessons you may open.</p>
  {#if mockSearch}
    <p class="rounded-field border border-line bg-warn-soft px-3 py-2 text-sm text-warn" role="note">Sample results: these are made up in the format of the search service, not real search results.</p>
  {/if}

  <form class="card space-y-3 rounded-card border border-line bg-card p-4 shadow-card md:p-5" onsubmit={run} role="search">
    <label class="block" for="search-q">
      <span class="mb-1.5 block text-[13px] font-semibold">Question</span>
    </label>
    <div class="flex flex-col gap-2 sm:flex-row">
      <div class="relative min-w-0 flex-1">
        <svg class="pointer-events-none absolute top-1/2 left-3.5 size-5 -translate-y-1/2 text-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" stroke-linecap="round" /></svg>
        <input
          id="search-q"
          class="min-h-12 w-full rounded-field border bg-card pr-3.5 pl-11 text-base placeholder:text-muted {fieldError ? 'border-brand' : 'border-field focus:border-maroon'}"
          type="search"
          maxlength={MAX_QUESTION}
          placeholder="Ask in your own words"
          autocomplete="off"
          aria-invalid={fieldError ? 'true' : undefined}
          aria-describedby="search-q-help{fieldError ? ' search-q-error' : ''}"
          bind:value={q}
        />
      </div>
      <button type="submit" class="inline-flex min-h-12 items-center justify-center rounded-field border border-maroon bg-maroon px-6 text-[15px] font-semibold text-white hover:bg-maroon-deep disabled:cursor-not-allowed disabled:opacity-50" disabled={loading}>Search</button>
    </div>
    {#if fieldError}<p id="search-q-error" class="text-[13px] font-semibold text-brand">Error: {fieldError}</p>{/if}
    <div class="flex flex-wrap items-end justify-between gap-3">
      {#if runs.length}
        <label class="block">
          <span class="mb-1.5 block text-[13px] font-semibold">Search in</span>
          <select class="min-h-11 max-w-full rounded-field border border-field bg-card px-3 text-[15px]" bind:value={inRun}>
            <option value="">All the lessons you may open</option>
            {#each runs as r (r.id)}<option value={r.short}>{r.name}</option>{/each}
          </select>
        </label>
      {/if}
      <p id="search-q-help" class="ml-auto text-xs text-muted">{count} / {MAX_QUESTION}</p>
    </div>
  </form>

  {#if loading}
    <p class="flex items-center gap-2 text-sm text-muted" role="status">
      <span class="size-4 animate-spin rounded-full border-2 border-line border-t-maroon" aria-hidden="true"></span>Searching...
    </p>
  {:else if error}
    <p class="rounded-field border border-line border-l-4 border-l-brand bg-card px-4 py-3 text-sm" role="alert">{error}</p>
  {:else if searched}
    {#if items.length}
      <p class="text-sm text-muted" role="status">{items.length} {items.length === 1 ? 'lesson' : 'lessons'} for "{asked}", best match first.</p>
    {/if}
    <div class="space-y-3">
      {#each items as it (it.run.id + it.item_id)}
        <section class="card rounded-card border border-line bg-card p-4 shadow-card md:p-5">
          <div class="flex items-start gap-3">
            <span class="mt-0.5 inline-flex min-w-14 shrink-0 justify-center rounded-field bg-brand-soft px-2 py-1 text-xs font-bold text-maroon">{kindName(it.kind)}</span>
            <div class="min-w-0 flex-1">
              <h2 class="text-base leading-snug font-bold">
                {#if it.read.allowed}<a class="hover:text-maroon hover:underline" href="/runs/{it.run.short}/items/{it.item_id}">{it.title}</a>{:else}{it.title}{/if}
              </h2>
              <p class="mt-0.5 text-[13px] text-muted">{it.course.title}, {it.run.name}</p>
            </div>
          </div>
          <div class="mt-3 space-y-2">
            {#each it.matches as m, i (i)}
              <p class="rounded-field border-l-4 border-l-gold bg-page px-3 py-2 text-sm" style="border-left: 4px solid var(--color-gold)">
                <span class="mb-0.5 block text-xs font-semibold text-maroon">{anchorLabel(m.anchor)}<span class="sr-only">:</span></span>
                <span class="text-ink">{m.snippet}</span>
              </p>
            {/each}
          </div>
          <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
            {#if it.read.allowed}
              <a class="btn-main" href="/runs/{it.run.short}/items/{it.item_id}">Open lesson</a>
              <a class="text-sm font-semibold text-maroon underline underline-offset-2" href="/runs/{it.run.short}">Open {it.run.name}</a>
            {:else}
              <p class="text-[13px] text-muted">You cannot open this lesson.</p>
            {/if}
          </div>
        </section>
      {:else}
        <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card">
          <p class="font-semibold">No lessons found for "{asked}".</p>
          <p class="mt-1 text-sm text-muted">Try other words, or search in all the lessons.</p>
        </div>
      {/each}
    </div>
  {:else}
    <p class="text-sm text-muted">Each result shows the page, slide, sheet or time in the video where it matched.</p>
  {/if}
</Page>
