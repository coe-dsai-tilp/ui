<script lang="ts">
  // /me (ui.md, Screens): the caller's reports, grievances and discussions, with status and due date.
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText, when } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { isLive, reasonName, typePlural, type Infraction, type Thread, type ThreadType } from '#lib/forum/types.ts';

  let all: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let kind: '' | ThreadType = $state('');
  // Warnings on record against the caller, which they may appeal (also when suspended).
  let infractions: Infraction[] = $state([]);

  let seq = 0;
  $effect(() => {
    if (!session.me) return;
    const id = session.me.id;
    // Only the newest read fills the page (after a sign-in as someone else too).
    const n = ++seq;
    loading = true;
    error = '';
    all = [];
    infractions = [];
    // mine=true: the service lists only the caller's own (and a suspended user may ask for nothing else but their grievances).
    const listing = api.list(session.caps.suspended ? { type: 'grievance', mine: true } : { mine: true });
    Promise.all([listing, api.infractions({ user: id }).catch(() => [] as Infraction[])])
      .then(([t, i]) => {
        if (n !== seq) return;
        all = t.filter((x) => x.author.id === id);
        infractions = i.filter((x) => x.user.id === id);
      })
      .catch((e) => { if (n === seq) error = errorText(e); })
      .finally(() => { if (n === seq) loading = false; });
  });
  // An open appeal of an infraction, among my grievances.
  const appeal = (i: Infraction) => all.find((t) => t.type === 'grievance' && t.infraction_id === i.id && isLive(t));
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
    {#if infractions.length}
      <section aria-labelledby="inf-h" class="card space-y-3 rounded-card border border-line bg-card p-4 shadow-card md:p-5" style="border-top: 4px solid var(--color-gold)">
        <h2 id="inf-h" class="text-base font-bold">Warnings on your account</h2>
        <p class="text-[13px] text-muted">A moderator recorded these. If one is wrong, appeal it: the Grievance Officer decides, never the person who recorded it.</p>
        <ul class="space-y-3">
          {#each infractions as i (i.id)}
            <li class="rounded-field border border-line p-3 text-sm">
              <p class="flex flex-wrap items-center gap-2"><span class="font-mono text-xs text-muted">{i.ref}</span><strong>{reasonName[i.reason]}</strong><span class="text-muted">{when(i.created_at)}</span><span class="ml-auto rounded-full bg-page px-2.5 py-0.5 text-xs font-semibold">{i.status === 'active' ? 'Active' : 'Overturned'}</span></p>
              <p class="mt-1 whitespace-pre-line">{i.body}</p>
              {#if i.status === 'active'}
                {#if appeal(i)}
                  <p class="mt-2 text-[13px]">Appealed: <a class="font-semibold underline" href="/threads/{appeal(i)!.ref}">{appeal(i)!.ref}</a></p>
                {:else}
                  <a class="mt-2 inline-block text-[13px] font-semibold text-maroon underline" href="/grievances/new?infraction={i.id}">Appeal this warning</a>
                {/if}
              {/if}
            </li>
          {/each}
        </ul>
      </section>
    {/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">{#each shown as t (t.id)}<ThreadCard thread={t} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">Nothing here yet.</p></div>
    {/if}
  {/if}
</Page>
