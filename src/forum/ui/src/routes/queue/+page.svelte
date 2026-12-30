<script lang="ts">
  // /queue (ui.md, For handlers): tabs for post reports, content reports and
  // grievances; filters assigned to me, unassigned, overdue. Overdue and near-due
  // first. Only the tabs the caller can handle show.
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { isLive, isOverdue, typePlural, type Thread, type ThreadType } from '#lib/forum/types.ts';

  const order: ThreadType[] = ['post_report', 'content_report', 'grievance'];
  const tabs = $derived(order.filter((t) => session.caps.handle.includes(t)));
  let tab: ThreadType | '' = $state('');
  let all: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let filter: 'all' | 'mine' | 'unassigned' | 'overdue' = $state('all');
  let openOnly = $state(true);

  $effect(() => {
    if (!tabs.includes(tab as ThreadType)) tab = tabs[0] ?? '';
  });
  // Only the answer for the newest tab counts: switching tabs quickly must not
  // show one tab's threads under another (as on Infractions).
  let seq = 0;
  $effect(() => {
    if (!session.me || !tab) return;
    session.me.id;
    const n = ++seq;
    loading = true;
    error = '';
    all = [];
    api.list({ type: tab })
      .then((t) => { if (n === seq) all = t; })
      .catch((e) => { if (n === seq) error = errorText(e); })
      .finally(() => { if (n === seq) loading = false; });
  });

  const due = (t: Thread) => (t.due_at ? new Date(t.due_at).getTime() : Infinity);
  const shown = $derived(
    all
      .filter((t) => !openOnly || isLive(t))
      .filter((t) => filter === 'all' || (filter === 'mine' && t.assignee?.id === session.me?.id) || (filter === 'unassigned' && !t.assignee) || (filter === 'overdue' && isOverdue(t)))
      .sort((a, b) => Number(isOverdue(b)) - Number(isOverdue(a)) || due(a) - due(b) || b.last_activity_at.localeCompare(a.last_activity_at))
  );
  const late = $derived(all.filter((t) => isOverdue(t)).length);
</script>

<Page title="Work queue">
  {#if !session.me}
    <SignInNeeded />
  {:else if !tabs.length}
    <Note>You do not handle reports or grievances.</Note>
  {:else}
    <div class="flex gap-1 border-b border-line" role="tablist" aria-label="Queues">
      {#each tabs as k (k)}
        <button type="button" role="tab" aria-selected={tab === k} class="-mb-px min-h-11 border-b-2 px-3 text-sm font-semibold {tab === k ? 'border-maroon text-maroon' : 'border-transparent text-muted hover:text-ink'}" onclick={() => (tab = k)}>{typePlural[k]}</button>
      {/each}
    </div>
    <div class="flex flex-wrap items-center gap-2">
      {#each [['all', 'All'], ['mine', 'Assigned to me'], ['unassigned', 'Unassigned'], ['overdue', `Overdue (${late})`]] as [k, label] (k)}
        <button type="button" aria-pressed={filter === k} class="min-h-9 rounded-full border px-3.5 text-[13px] font-semibold {filter === k ? 'border-maroon bg-brand-soft text-maroon' : 'border-field bg-card text-ink hover:border-maroon'}" onclick={() => (filter = k as typeof filter)}>{label}</button>
      {/each}
      <label class="ml-auto flex items-center gap-2 text-[13px]"><input type="checkbox" class="size-4 accent-[var(--color-maroon)]" bind:checked={openOnly} />Open and in progress only</label>
    </div>
    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">{#each shown as t (t.id)}<ThreadCard thread={t} showType={false} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">Nothing to handle here.</p></div>
    {/if}
  {/if}
</Page>
