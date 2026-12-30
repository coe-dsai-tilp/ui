<script lang="ts">
  // Who reads an internal note (pgdb: thread.audience, 1 to 50 users). People are
  // picked from the Run (its role holders and its forum, as far as the caller may
  // know them), found by exact email (Core, needs user.read), or added by user id.
  // The service checks the list again; it also warns about readers without a staff
  // role at the Run, who will not be able to read the note.
  import Button from './Button.svelte';
  import { api, errorText, live } from '#lib/forum/api.ts';
  import { isUuid, MAX_AUDIENCE, type Person } from '#lib/forum/types.ts';

  // Also used to invite people to a report or grievance: legend, help, max and
  // exclude (ids that cannot be picked, with the reason) say so.
  let {
    value = $bindable([]),
    run = '',
    subject = '',
    error = '',
    legend = 'Who reads it',
    help = 'Only the people you pick, and staff who read notes, see it. Someone without a staff role at the Run cannot read it, even if picked.',
    max = MAX_AUDIENCE,
    exclude = {}
  }: { value: Person[]; run?: string; subject?: string; error?: string; legend?: string; help?: string; max?: number; exclude?: Record<string, string> } = $props();

  let options: Person[] = $state([]);
  let optionsFor = $state('');
  let loadingOptions = $state(false);
  let optionsError = $state('');
  let pick = $state('');
  let email = $state('');
  let userId = $state('');
  let msg = $state('');
  let busy = $state(false);
  const uid = $props.id();

  const full = $derived(value.length >= max);
  const free = $derived(options.filter((o) => !value.some((v) => v.id === o.id) && o.id !== subject.trim().toLowerCase() && !exclude[o.id]));

  // A new Run means a new list of people; what was picked stays.
  $effect(() => {
    if (run.trim() !== optionsFor) {
      options = [];
      optionsError = '';
      pick = '';
    }
  });

  async function loadOptions() {
    const r = run.trim();
    if (!r || loadingOptions) return;
    loadingOptions = true;
    optionsError = '';
    try {
      const got = await api.runPeople(r);
      if (run.trim() !== r) return;
      options = got;
      optionsFor = r;
      if (!got.length) optionsError = 'Nobody you may see in this Run yet. Add people by email or user id.';
    } catch (e) {
      if (run.trim() === r) optionsError = errorText(e);
    } finally {
      loadingOptions = false;
    }
  }

  // One rule for every way of adding someone.
  function add(p: Person): boolean {
    msg = '';
    if (value.some((v) => v.id === p.id)) return void (msg = `${p.display_name} is already ${legend === 'Who reads it' ? 'a reader' : 'picked'}.`), false;
    if (subject.trim() && p.id === subject.trim().toLowerCase()) return void (msg = 'The person the note is about cannot be a reader.'), false;
    if (exclude[p.id]) return void (msg = exclude[p.id]), false;
    if (full) return void (msg = `At most ${max} people can be picked.`), false;
    value = [...value, p];
    return true;
  }
  function addPicked() {
    const p = options.find((o) => o.id === pick);
    if (p && add(p)) pick = '';
  }
  async function addEmail() {
    const e = email.trim();
    if (!e || busy) return void (msg = e ? '' : 'Write an email address.');
    busy = true;
    msg = '';
    try {
      const p = await api.findByEmail(e);
      if (email.trim() === e && add(p)) email = '';
    } catch (err) {
      msg = errorText(err);
    } finally {
      busy = false;
    }
  }
  async function addId() {
    const id = userId.trim().toLowerCase();
    if (!id) return void (msg = 'Paste a user id.');
    if (live && !isUuid(id)) return void (msg = 'A user id looks like a0000000-0000-4000-8000-000000000001.');
    busy = true;
    try {
      const p = await api.person(id);
      if (userId.trim().toLowerCase() === id && add(p)) userId = '';
    } finally {
      busy = false;
    }
  }
  const remove = (id: string) => {
    value = value.filter((v) => v.id !== id);
    msg = '';
  };
</script>

<fieldset class="space-y-3 rounded-field border border-line bg-card p-3" aria-describedby="{uid}-help">
  <legend class="px-1 text-[13px] font-semibold">{legend} ({value.length} of {max})</legend>
  <p id="{uid}-help" class="text-xs text-muted">{help}</p>

  {#if value.length}
    <ul class="flex flex-wrap gap-2" aria-label={legend === 'Who reads it' ? 'Readers' : legend}>
      {#each value as p (p.id)}
        <li class="flex items-center gap-1 rounded-full border border-field bg-page py-0.5 pr-1 pl-3 text-[13px]">
          <span>{p.display_name}</span>
          <button type="button" class="flex size-7 items-center justify-center rounded-full text-muted hover:bg-card hover:text-maroon" aria-label="Remove {p.display_name}" onclick={() => remove(p.id)}>×</button>
        </li>
      {/each}
    </ul>
  {:else}
    <p class="text-[13px] text-muted">Nobody yet.</p>
  {/if}
  {#if error}<p class="text-[13px] font-semibold text-brand" role="alert">Error: {error}</p>{/if}

  {#if run.trim()}
    {#if optionsFor === run.trim() && free.length}
      <div class="flex flex-wrap items-end gap-2">
        <label class="block min-w-0 flex-1">
          <span class="mb-1.5 block text-[13px] font-semibold">People of this Run</span>
          <select class="min-h-11 w-full rounded-field border border-field bg-card px-3 text-[15px]" bind:value={pick}>
            <option value="">Choose</option>
            {#each free as o (o.id)}<option value={o.id}>{o.display_name}</option>{/each}
          </select>
        </label>
        <Button onclick={addPicked} disabled={!pick || full} aria-label="Add the person chosen">Add</Button>
      </div>
    {:else if optionsFor !== run.trim()}
      <Button onclick={loadOptions} disabled={loadingOptions}>{loadingOptions ? 'Loading...' : 'Show people of this Run'}</Button>
    {/if}
    {#if optionsError}<p class="text-[13px] text-muted">{optionsError}</p>{/if}
  {/if}

  <div class="grid gap-2 sm:grid-cols-2">
    <div class="flex items-end gap-2">
      <label class="block min-w-0 flex-1">
        <span class="mb-1.5 block text-[13px] font-semibold">Add by email</span>
        <input type="email" class="min-h-11 w-full rounded-field border border-field bg-card px-3 text-[15px]" placeholder="name@thapar.edu" bind:value={email} oninput={() => (msg = '')} onkeydown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addEmail(); } }} />
      </label>
      <Button onclick={addEmail} disabled={busy || full} aria-label="Add the person with this email">Add</Button>
    </div>
    <div class="flex items-end gap-2">
      <label class="block min-w-0 flex-1">
        <span class="mb-1.5 block text-[13px] font-semibold">Add by user id</span>
        <input class="min-h-11 w-full rounded-field border border-field bg-card px-3 font-mono text-[13px]" placeholder="a0000000-0000-4000-8000-..." bind:value={userId} oninput={() => (msg = '')} onkeydown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addId(); } }} />
      </label>
      <Button onclick={addId} disabled={busy || full} aria-label="Add the person with this user id">Add</Button>
    </div>
  </div>
  {#if msg}<p class="text-[13px] font-semibold text-brand" role="status">{msg}</p>{/if}
</fieldset>
