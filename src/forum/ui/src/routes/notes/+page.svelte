<script lang="ts">
  // /notes (ui.md, For handlers): internal notes the caller may read, with a
  // filter by subject, and "New note". A note has a Run, an optional subject (a
  // Run, a lesson, a User, an Enrolment), its readers and its text, and says who
  // will read it. The author may edit it for 5 minutes.
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import ThreadCard from '#lib/components/ThreadCard.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import AudiencePicker from '#lib/components/AudiencePicker.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import type { Person, Thread } from '#lib/forum/types.ts';

  let notes: Thread[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let subject = $state('');
  let writing = $state(false);
  let n = $state({ run: '', aboutType: '', aboutRef: '', title: '', body: '' });
  let readers: Person[] = $state([]);
  let errs = $state({ readers: '', title: '', body: '', about: '' });
  let busy = $state(false);
  // After a save with warnings: the new note, and who will not be able to read it.
  let saved = $state<{ ref: string; warnings: string[] } | null>(null);

  // Only the newest read fills the page (also after signing in as someone else).
  let seq = 0;
  $effect(() => {
    if (!session.me) return;
    session.me.id;
    saved = null;
    writing = false;
    const n = ++seq;
    loading = true;
    error = '';
    notes = [];
    api.list({ type: 'staff_note' })
      .then((t) => { if (n === seq) notes = t; })
      .catch((e) => { if (n === seq) error = errorText(e); })
      .finally(() => { if (n === seq) loading = false; });
  });
  // A reader added clears "Pick at least one reader."; choosing "Nothing in particular" clears the about error.
  $effect(() => {
    if (readers.length) errs.readers = '';
  });
  $effect(() => {
    if (!n.aboutType) errs.about = '';
  });
  const shown = $derived(notes.filter((t) => {
    const q = subject.trim().toLowerCase();
    return !q || (t.run?.short ?? '').includes(q) || t.title.toLowerCase().includes(q) || (t.subject?.ref ?? '').toLowerCase().includes(q);
  }));

  // The service names a reader by id; show the name that was picked.
  // A warning names a reader by id ("user <id> holds no staff permission ..."): put
  // their name in, from the saved note's readers (the service names them) or from
  // the people picked, whichever has a real name and not only "User 0000a6".
  const real = (p?: Person) => !!p && !/^User [0-9a-f]{6}$/i.test(p.display_name);
  const warningText = (w: string, readers: Person[], picked: Person[]) =>
    [...readers, ...picked].reduce((s, p) => {
      const best = [readers.find((r) => r.id === p.id), picked.find((r) => r.id === p.id)].find(real) ?? p;
      return s.replace(`user ${p.id}`, best.display_name);
    }, w);

  async function save(e: SubmitEvent) {
    e.preventDefault();
    if (busy) return;
    errs = {
      readers: readers.length ? '' : 'Pick at least one reader.',
      title: n.title.trim() ? '' : 'Give the note a title.',
      body: n.body.trim() ? '' : 'Write the note.',
      about: n.aboutType && !n.aboutRef.trim() ? 'Say which one it is about, or choose "Nothing in particular".' : ''
    };
    if (Object.values(errs).some(Boolean)) return;
    busy = true;
    error = '';
    const sent = [...readers];
    try {
      const t = await api.create({
        type: 'staff_note',
        run: n.run.trim() || undefined,
        audience: sent.map((p) => p.id),
        subject: n.aboutType ? { type: n.aboutType, ref: n.aboutRef.trim() } : null,
        title: n.title.trim(),
        body: n.body.trim()
      });
      if (t.warnings?.length) {
        saved = { ref: t.ref, warnings: t.warnings.map((w) => warningText(w, t.audience, sent)) };
        writing = false;
        n = { run: '', aboutType: '', aboutRef: '', title: '', body: '' };
        readers = [];
        notes = await api.list({ type: 'staff_note' }).catch(() => notes);
      } else await goto(`/threads/${t.ref}`);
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
        <input class="min-h-11 w-56 rounded-field border border-field bg-card px-3 text-[15px]" placeholder="Run code, title or subject" bind:value={subject} />
      </label>
      {#if session.caps.create.includes('staff_note') && !writing}<span class="ml-auto"><Button variant="primary" onclick={() => { writing = true; saved = null; }}>New note</Button></span>{/if}
    </div>
    {#if saved}
      <Note tone="info">
        <p class="font-semibold">Note {saved.ref} saved.</p>
        <p class="mt-1">Some readers you picked hold no staff role at this Run, so they cannot read it:</p>
        <ul class="mt-1 list-disc pl-5">{#each saved.warnings as w (w)}<li>{w}</li>{/each}</ul>
        <a class="mt-2 inline-block font-semibold underline" href="/threads/{saved.ref}">Open the note</a>
      </Note>
    {/if}
    {#if writing}
      <form class="card space-y-3 rounded-card border border-warn/40 bg-warn-soft/60 p-4 md:p-5" onsubmit={save} novalidate>
        <h2 class="text-base font-bold">New internal note</h2>
        <Input label="Run (code)" hint="The Run the note belongs to. Leave empty only if you are course or platform staff." placeholder="b71-001" bind:value={n.run} />
        <div class="grid gap-3 sm:grid-cols-[12rem_1fr]">
          <label class="block">
            <span class="mb-1.5 block text-[13px] font-semibold">About</span>
            <select class="min-h-11 w-full rounded-field border border-field bg-card px-3 text-[15px]" bind:value={n.aboutType}>
              <option value="">Nothing in particular</option>
              <option value="run">A Run</option>
              <option value="item">A lesson</option>
              <option value="user">A person</option>
              <option value="enrolment">An enrolment</option>
            </select>
          </label>
          {#if n.aboutType}
            <Input label={n.aboutType === 'user' ? 'Their user id' : n.aboutType === 'item' ? 'Lesson id' : n.aboutType === 'run' ? 'Run code' : 'Enrolment id'} error={errs.about} oninput={() => (errs.about = '')} bind:value={n.aboutRef} />
          {/if}
        </div>
        <AudiencePicker bind:value={readers} run={n.run} subject={n.aboutType === 'user' ? n.aboutRef : ''} error={errs.readers} />
        <Input label="Title" maxlength={200} error={errs.title} oninput={() => (errs.title = '')} bind:value={n.title} />
        <Textarea label="Note" maxlength={10000} error={errs.body} oninput={() => (errs.body = '')} bind:value={n.body} />
        <p class="text-[13px] font-semibold text-warn">Only the readers you picked, and staff who read notes, see this.</p>
        {#if error}<Note tone="alert">{error}</Note>{/if}
        <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Save note</Button><Button onclick={() => (writing = false)}>Cancel</Button></div>
      </form>
    {:else if error}
      <Note tone="alert">{error}</Note>
    {/if}
    {#if loading}
      <p class="text-sm text-muted">Loading...</p>
    {:else if shown.length}
      <ul class="space-y-3">{#each shown as t (t.id)}<ThreadCard thread={t} showType={false} />{/each}</ul>
    {:else}
      <div class="card rounded-card border border-line bg-card p-5 text-center shadow-card"><p class="font-semibold">No notes you may read.</p></div>
    {/if}
  {/if}
</Page>
