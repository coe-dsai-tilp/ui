<script lang="ts">
  // POST /api/v1/search of the search service (search repo, docs/api.md).
  // The service decides who finds what; this page only asks and shows the answer.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Input from '#lib/components/Input.svelte';
  import { latestRead } from '#lib/api/client.ts';
  import { isStaff, session } from '#lib/api/session.svelte.ts';
  import { anchorLabel, checkQuestion, MAX_QUESTION, mockSearch, searchError, searchLessons, type SearchItem } from '#lib/api/search.ts';

  let q = $state('');
  let asked = $state('');
  let items: SearchItem[] = $state([]);
  let searched = $state(false);
  let loading = $state(false);
  let error = $state('');
  let fieldError = $state('');

  const reads = latestRead();
  const who = $derived(session.me ? (session.me.display_name ?? session.me.email) : 'a visitor');

  // A new account sees different lessons, so the old answer is dropped.
  $effect(() => {
    session.me?.id;
    reads.invalidate();
    items = [];
    searched = false;
    error = '';
    loading = false;
  });

  async function run(e: SubmitEvent) {
    e.preventDefault();
    fieldError = checkQuestion(q);
    if (fieldError) return;
    const current = reads.start();
    loading = true;
    error = '';
    asked = q.trim();
    try {
      const reply = await searchLessons(q, { signedIn: !!session.me, staff: isStaff() });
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
</script>

<Page title="Search lessons">
  <p class="text-sm">Searches inside lessons. You are searching as <strong>{who}</strong>, so you find only the lessons you may open.</p>
  {#if mockSearch}
    <p class="rounded-field border border-line bg-warn-soft px-3 py-2 text-sm text-warn" role="note">Sample results: these are made up in the format of the search service, not real search results.</p>
  {/if}
  <form class="space-y-2" onsubmit={run} role="search">
    <Input label="Question" type="search" maxlength={MAX_QUESTION} error={fieldError} bind:value={q} />
    <button type="submit" class="inline-flex min-h-11 items-center justify-center rounded-field border border-maroon bg-maroon px-5 text-[15px] font-semibold text-white hover:bg-maroon-deep disabled:cursor-not-allowed disabled:opacity-50" disabled={loading}>Search</button>
  </form>

  {#if loading}
    <p>Searching...</p>
  {:else if error}
    <p role="alert">{error}</p>
  {:else if searched}
    {#each items as it (it.run.id + it.item_id)}
      <Box title={it.title}>
        <p class="text-sm">{it.course.title}, {it.run.name}. Kind: {it.kind}</p>
        <ul class="list-disc pl-5 text-sm">
          {#each it.matches as m, i (i)}
            <li><strong>{anchorLabel(m.anchor)}:</strong> {m.snippet}</li>
          {/each}
        </ul>
        {#if it.read.allowed}
          <a class="underline" href="/runs/{it.run.short}">Open {it.run.name}</a>
        {/if}
      </Box>
    {:else}
      <p>No lessons found for "{asked}".</p>
    {/each}
  {/if}
</Page>
