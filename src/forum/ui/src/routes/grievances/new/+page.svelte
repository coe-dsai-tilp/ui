<script lang="ts">
  // /grievances/new (ui.md, Screens): the private complaint form. It says plainly
  // that only the Grievance Officer sees it, and when to expect an answer.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import FilePicker from '#lib/components/FilePicker.svelte';
  import { api, errorText, when } from '#lib/forum/api.ts';
  import { flash, session } from '#lib/forum/session.svelte.ts';
  import { reasonName, type Infraction } from '#lib/forum/types.ts';

  let title = $state('');
  let body = $state('');
  let errs = $state({ title: '', body: '' });
  let error = $state('');
  let busy = $state(false);
  let file: File | null = $state(null);
  // ?infraction=<id>: this complaint appeals a warning on record (pgdb, thread.infraction_id).
  const infractionId = $derived(page.url.searchParams.get('infraction') ?? '');
  let appealed = $state<Infraction | null>(null);
  let appealError = $state('');
  $effect(() => {
    const id = infractionId;
    appealed = null;
    appealError = '';
    if (!id || !session.me) return;
    api.infraction(id)
      .then((i) => {
        if (id !== infractionId) return;
        if (i.user.id !== session.me?.id) appealError = 'You can appeal only a warning recorded against you.';
        else if (i.status !== 'active') appealError = 'This warning is already overturned, so there is nothing to appeal.';
        else {
          appealed = i;
          if (!title) title = `Appeal against ${i.ref}`;
        }
      })
      .catch((e) => { if (id === infractionId) appealError = errorText(e); });
  });

  async function send(e: SubmitEvent) {
    e.preventDefault();
    errs = { title: title.trim() ? '' : 'Give your complaint a title.', body: body.trim() ? '' : 'Describe what happened.' };
    if (errs.title || errs.body || busy || (infractionId && !appealed)) return;
    busy = true;
    error = '';
    try {
      const t = await api.create({ type: 'grievance', title: title.trim(), body: body.trim(), ...(appealed ? { infraction_id: appealed.id } : {}) });
      // The complaint is sent first; a file that fails does not undo it.
      if (file) await api.attach(t.ref, file).catch((e) => Object.assign(flash, { text: `Your complaint was sent, but the file was not attached: ${errorText(e)}`, tone: 'alert' }));
      await goto(`/threads/${t.ref}`);
    } catch (err) {
      error = errorText(err);
    } finally {
      busy = false;
    }
  }
</script>

<Page title={infractionId ? 'Appeal a warning' : 'Complain to the Grievance Officer'}>
  {#if !session.me}
    <SignInNeeded />
  {:else}
    {#if infractionId}
      {#if appealed}
        <div class="card rounded-card border border-line bg-card p-4 text-sm shadow-card" style="border-left: 4px solid var(--color-gold)">
          <p class="text-xs font-semibold text-muted">You are appealing</p>
          <p><span class="font-mono text-xs">{appealed.ref}</span> · {reasonName[appealed.reason]} · recorded {when(appealed.created_at)}</p>
          <p class="mt-1 whitespace-pre-line">{appealed.body}</p>
          <p class="mt-2 text-xs text-muted">The Grievance Officer decides. Whoever recorded the warning does not see your appeal.</p>
        </div>
      {:else if appealError}
        <Note tone="alert">{appealError} <a class="underline" href="/grievances/new">File a complaint instead</a></Note>
      {:else}
        <p class="text-sm text-muted">Loading the warning...</p>
      {/if}
    {/if}
    <div class="grid gap-4 md:grid-cols-[1fr_18rem]">
      <form class="card space-y-4 rounded-card border border-line bg-card p-4 shadow-card md:p-5" onsubmit={send}>
        <Input label="Title" maxlength={200} error={errs.title} oninput={() => (errs.title = '')} bind:value={title} />
        <Textarea label="What happened" hint="Dates, courses and names help the Officer." rows={7} error={errs.body} oninput={() => (errs.body = '')} bind:value={body} />
        <FilePicker bind:file />
        {#if error}<Note tone="alert">{error}</Note>{/if}
        <Button variant="primary" type="submit" disabled={busy || (!!infractionId && !appealed)}>{infractionId ? 'Send appeal' : 'Send complaint'}</Button>
      </form>
      <aside class="card h-fit space-y-2 rounded-card border border-line bg-card p-4 text-sm shadow-card" style="border-top: 4px solid var(--color-gold)">
        <h2 class="font-bold">Before you send</h2>
        <p><strong>Private.</strong> Only you and the Grievance Officer see it.</p>
        <p><strong>Answer.</strong> The Officer acknowledges it within 24 hours and answers within 15 days.</p>
        <p class="text-xs text-muted">You can follow it, reply and withdraw it under My threads.</p>
      </aside>
    </div>
  {/if}
</Page>
