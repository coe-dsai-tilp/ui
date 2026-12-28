<script lang="ts">
  // /grievances/new (ui.md, Screens): the private complaint form. It says plainly
  // that only the Grievance Officer sees it, and when to expect an answer.
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import Input from '#lib/components/Input.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import { api, errorText } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';

  let title = $state('');
  let body = $state('');
  let errs = $state({ title: '', body: '' });
  let error = $state('');
  let busy = $state(false);

  async function send(e: SubmitEvent) {
    e.preventDefault();
    errs = { title: title.trim() ? '' : 'Give your complaint a title.', body: body.trim() ? '' : 'Describe what happened.' };
    if (errs.title || errs.body || busy) return;
    busy = true;
    error = '';
    try {
      const t = await api.create({ type: 'grievance', title: title.trim(), body: body.trim() });
      await goto(`/threads/${t.ref}`);
    } catch (err) {
      error = errorText(err);
    } finally {
      busy = false;
    }
  }
</script>

<Page title="Complain to the Grievance Officer">
  {#if !session.me}
    <SignInNeeded />
  {:else}
    <div class="grid gap-4 md:grid-cols-[1fr_18rem]">
      <form class="card space-y-4 rounded-card border border-line bg-card p-4 shadow-card md:p-5" onsubmit={send}>
        <Input label="Title" maxlength={200} error={errs.title} bind:value={title} />
        <Textarea label="What happened" hint="Dates, courses and names help the Officer." rows={7} error={errs.body} bind:value={body} />
        <p class="text-xs text-muted">Attaching a file is not connected yet.</p>
        {#if error}<Note tone="alert">{error}</Note>{/if}
        <Button variant="primary" type="submit" disabled={busy}>Send complaint</Button>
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
