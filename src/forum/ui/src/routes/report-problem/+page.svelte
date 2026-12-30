<script lang="ts">
  // /report-problem?run={run}&item={item} (ui.md, Screens): the content problem
  // form, with the Run and item filled in from the link on the lesson page.
  import { page } from '$app/state';
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import FilePicker from '#lib/components/FilePicker.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { flash, session } from '#lib/forum/session.svelte.ts';

  const run = page.url.searchParams.get('run') ?? '';
  const item = page.url.searchParams.get('item') ?? '';
  let runName = $state('');
  let title = $state('');
  let body = $state('');
  let errs = $state({ title: '', body: '' });
  let error = $state('');
  let busy = $state(false);
  let file: File | null = $state(null);

  $effect(() => {
    if (run) api.runName({ id: run, short: run }).then((r) => (runName = r.name ?? run));
  });

  async function send(e: SubmitEvent) {
    e.preventDefault();
    errs = { title: title.trim() ? '' : 'Say in a few words what is wrong.', body: body.trim() ? '' : 'Describe the problem.' };
    if (errs.title || errs.body || busy) return;
    busy = true;
    error = '';
    try {
      const t = await api.create({ type: 'content_report', run, title: title.trim(), body: body.trim(), subject: item ? { type: 'item', ref: item } : null });
      // The report is sent first; a file that fails does not undo it.
      if (file) await api.attach(t.ref, file).catch((e) => Object.assign(flash, { text: `Your report was sent, but the file was not attached: ${errorText(e)}`, tone: 'alert' }));
      await goto(`/threads/${t.ref}`);
    } catch (err) {
      error = errorText(err);
    } finally {
      busy = false;
    }
  }
</script>

<Page title="Report a problem with a lesson">
  {#if !session.me}
    <SignInNeeded />
  {:else if !run}
    <Note tone="alert">Open this form from the lesson that has the problem, with its "Report a problem" link.</Note>
  {:else}
    <form class="card max-w-2xl space-y-4 rounded-card border border-line bg-card p-4 shadow-card md:p-5" onsubmit={send}>
      <dl class="grid gap-1 text-sm">
        <div class="flex gap-2"><dt class="text-muted">Run</dt><dd class="font-semibold">{runName || run}</dd></div>
        {#if item}<div class="flex gap-2"><dt class="text-muted">Lesson</dt><dd class="font-mono">{item}</dd></div>{/if}
      </dl>
      <p class="rounded-field bg-page px-3 py-2 text-[13px]">Who sees this: you and the authors of this Run.</p>
      <Input label="What is wrong" placeholder="For example: no captions on the video" maxlength={200} error={errs.title} oninput={() => (errs.title = '')} bind:value={title} />
      <Textarea label="Details" hint="Where in the lesson, and what you expected." error={errs.body} oninput={() => (errs.body = '')} bind:value={body} />
      <FilePicker bind:file />
      {#if error}<Note tone="alert">{error}</Note>{/if}
      <Button variant="primary" type="submit" disabled={busy}>Send report</Button>
    </form>
  {/if}
</Page>
