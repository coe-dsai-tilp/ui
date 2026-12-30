<script lang="ts">
  // Forum home: the Runs whose discussions the caller can open, and the latest discussions.
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import type { RunRef, Thread } from '#lib/forum/types.ts';

  let runs: RunRef[] = $state([]);
  let latest: Thread[] = $state([]);
  let names: Record<string, string> = $state({});
  let loading = $state(true);
  let error = $state('');
  let code = $state('');

  // Only the newest read fills the page (also after signing in as someone else).
  let seq = 0;
  $effect(() => {
    if (!session.me) return;
    session.me.id;
    const n = ++seq;
    loading = true;
    error = '';
    Promise.all([api.myRuns(), api.list({ type: 'discussion' })])
      .then(async ([r, t]) => {
        if (n !== seq) return;
        runs = r;
        latest = t.slice(0, 5);
        for (const x of t) if (x.run && !names[x.run.id]) names[x.run.id] = (await api.runName(x.run)).name ?? '';
      })
      .catch((e) => { if (n === seq) error = errorText(e); })
      .finally(() => { if (n === seq) loading = false; });
  });
</script>

<Page title="Discussions">
  {#if !session.me}
    <SignInNeeded />
  {:else}
    <p class="text-sm">Each Run has its own discussions. Only the learners and staff of a Run see them.</p>
    {#if error}<Note tone="alert">{error}</Note>{/if}
    <section aria-labelledby="runs-h" class="space-y-3">
      <h2 id="runs-h" class="text-lg font-bold">Your Runs</h2>
      {#if loading}
        <p class="text-sm text-muted">Loading...</p>
      {:else if runs.length}
        <ul class="grid gap-3 sm:grid-cols-2">
          {#each runs as r (r.id)}
            <li class="card flex flex-col rounded-card border border-line bg-card p-4 shadow-card">
              <span class="font-mono text-xs text-muted">{r.short}</span>
              <span class="mt-0.5 font-bold">{r.name}</span>
              <a class="btn-main mt-3 self-start" href="/runs/{r.short}/discussions">Open discussions</a>
            </li>
          {/each}
        </ul>
      {:else}
        <p class="text-sm text-muted">You are not a learner of any Run yet.</p>
      {/if}
      <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); if (code.trim()) goto(`/runs/${encodeURIComponent(code.trim())}/discussions`); }}>
        <label class="block">
          <span class="mb-1.5 block text-[13px] font-semibold">Open a Run by its code</span>
          <input class="min-h-11 w-44 rounded-field border border-field bg-card px-3 font-mono text-[15px]" placeholder="b71-001" bind:value={code} />
        </label>
        <button class="btn-ghost" type="submit">Open</button>
      </form>
    </section>
    {#if latest.length}
      <section aria-labelledby="latest-h" class="space-y-3">
        <h2 id="latest-h" class="text-lg font-bold">Latest discussions</h2>
        <ul class="space-y-3">
          {#each latest as t (t.id)}<ThreadCard thread={t} showType={false} runName={t.run ? names[t.run.id] : ''} />{/each}
        </ul>
      </section>
    {/if}
  {/if}
</Page>
