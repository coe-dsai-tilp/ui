<script lang="ts">
  // /me (ui.md, Screens): the caller's reports, grievances and discussions, with status and due date.
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { typePlural, type Thread, type ThreadType } from '#lib/forum/types.ts';

  let all: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let kind: '' | ThreadType = $state('');

  $effect(() => {
    if (!session.me) return;
    const id = session.me.id;
    loading = true;
    error = '';
    api.list()
      .then((t) => (all = t.filter((x) => x.author.id === id)))
      .catch((e) => (error = errorText(e)))
      .finally(() => (loading = false));
  });
  const shown = $derived(all.filter((t) => !kind || t.type === kind));
  const tabs: [string, string][] = [['', 'All'], ...(['discussion', 'post_report', 'content_report', 'grievance'] as ThreadType[]).map((k): [string, string] => [k, typePlural[k]])];
</script>

<Page title="My threads">
  {#if !session.me}
    <SignInNeeded />
  {:else}
    <div class="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 md:mx-0 md:px-0" role="group" aria-label="Show">
      {#each tabs as [k, label] (k)}
        <button type="button" aria-pressed={kind === k} class="min-h-10 shrink-0 rounded-full border px-4 text-sm font-semibold {kind === k ? 'border-maroon bg-maroon text-white' : 'border-field bg-card text-ink hover:border-maroon'}" onclick={() => (kind = k as typeof kind)}>
          {label} ({all.filter((t) => !k || t.type === k).length})
        </button>
      {/each}
    </div>
    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">{#each shown as t (t.id)}<ThreadCard thread={t} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">Nothing here yet.</p></div>
    {/if}
  {/if}
</Page>
