<script lang="ts">
  // /infractions: warnings on record, for infraction.record holders (forum
  // moderators, platform admins). Each one links to the report it came from. Its
  // User sees their own under My threads and may appeal there.
  import Page from '#lib/components/Page.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Note from '#lib/components/Note.svelte';
  import { api, errorText, when } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { reasonName, type Infraction } from '#lib/forum/types.ts';

  let items: Infraction[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let status: '' | 'active' | 'overturned' = $state('active');
  let q = $state('');

  let seq = 0;
  $effect(() => {
    if (!session.me || !session.caps.infraction_record) return;
    const s = status;
    const n = ++seq;
    loading = true;
    error = '';
    api.infractions(s ? { status: s } : {})
      .then((i) => { if (n === seq) items = i; })
      .catch((e) => { if (n === seq) error = errorText(e); })
      .finally(() => { if (n === seq) loading = false; });
  });
  const shown = $derived(items.filter((i) => !q.trim() || `${i.ref} ${i.user.display_name} ${i.body}`.toLowerCase().includes(q.trim().toLowerCase())));
</script>

<Page title="Infractions">
  {#if !session.me}
    <SignInNeeded />
  {:else if !session.caps.infraction_record}
    <Note tone="alert">Only forum moderators and platform admins see infractions. Your own warnings are under <a class="underline" href="/me">My threads</a>.</Note>
  {:else}
    <p class="text-sm">Warnings on record. Record one from a report on a post. A person may appeal theirs; the Grievance Officer decides and may overturn it.</p>
    <div class="flex flex-wrap items-end gap-3">
      <div class="flex gap-2" role="group" aria-label="Show">
        {#each [['active', 'Active'], ['overturned', 'Overturned'], ['', 'All']] as [k, label] (k)}
          <button type="button" aria-pressed={status === k} class="min-h-10 rounded-full border px-4 text-sm font-semibold {status === k ? 'border-maroon bg-maroon text-white' : 'border-field bg-card text-ink hover:border-maroon'}" onclick={() => (status = k as typeof status)}>{label}</button>
        {/each}
      </div>
      <label class="block">
        <span class="mb-1.5 block text-[13px] font-semibold">Search</span>
        <input class="min-h-11 w-56 rounded-field border border-field bg-card px-3 text-[15px]" placeholder="Name, ref or text" bind:value={q} />
      </label>
    </div>
    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">
        {#each shown as i (i.id)}
          <li class="card rounded-card border border-line bg-card p-4 shadow-card md:p-5">
            <p class="flex flex-wrap items-center gap-2 text-xs"><span class="font-mono text-muted">{i.ref}</span><span class="font-semibold tracking-wide text-maroon uppercase">{reasonName[i.reason]}</span><span class="ml-auto rounded-full bg-page px-2.5 py-0.5 font-semibold">{i.status === 'active' ? 'Active' : `Overturned${i.overturned_at ? ` ${when(i.overturned_at)}` : ''}`}</span></p>
            <h2 class="mt-1.5 text-base font-bold">{i.user.display_name}</h2>
            <p class="mt-1 text-sm whitespace-pre-line">{i.body}</p>
            <p class="mt-2 text-[13px] text-muted">Recorded {when(i.created_at)} by {i.recorded_by.display_name}{#if i.report_id} · <a class="underline" href="/threads/{i.report_id}">the report</a>{/if}</p>
          </li>
        {/each}
      </ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">No infractions here.</p></div>
    {/if}
  {/if}
</Page>
