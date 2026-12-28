<script lang="ts">
  // /threads/{ref} (ui.md, Screens): one screen for every type. The opening post,
  // the replies oldest first and a reply box; what shows depends on can and the
  // type. Handlers also get the handler panel and the history.
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import ThreadStatus from '#lib/components/ThreadStatus.svelte';
  import Due from '#lib/components/Due.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Input from '#lib/components/Input.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import { api, errorText, when, PLATFORM } from '#lib/forum/api.ts';
  import { session } from '#lib/forum/session.svelte.ts';
  import { assignable, needsResolution, nextStatuses, statusName, typeName, type ForumEvent, type Reply, type Thread } from '#lib/forum/types.ts';

  const ref = $derived(page.params.ref ?? '');
  let t = $state<Thread | null>(null);
  let replies: Reply[] = $state([]);
  let events: ForumEvent[] = $state([]);
  let runName = $state('');
  let loading = $state(true);
  let error = $state('');
  let said = $state('');
  let busy = $state(false);

  // Reply box
  let text = $state('');
  let internal = $state(false);
  let textErr = $state('');
  // Edit
  let editing = $state(false);
  let eTitle = $state('');
  let eBody = $state('');
  // Report a post
  let reporting = $state('');
  let reason = $state('abuse');
  let rNote = $state('');
  // Handler panel
  let next = $state('');
  let resolution = $state('');
  let resErr = $state('');

  async function load(quiet = false) {
    if (!quiet) loading = true;
    error = '';
    try {
      const got = await api.get(ref);
      t = got;
      replies = await api.replies(ref);
      events = got.can.handle ? await api.events(ref).catch(() => []) : [];
      runName = got.run ? ((await api.runName(got.run)).name ?? '') : '';
      next = '';
    } catch (e) {
      t = null;
      error = errorText(e);
    } finally {
      loading = false;
    }
  }
  $effect(() => {
    if (!session.me) return;
    session.me.id;
    ref;
    said = '';
    load();
  });

  async function act(what: () => Promise<unknown>, done: string) {
    if (busy) return;
    busy = true;
    error = '';
    try {
      await what();
      await load(true);
      said = done;
    } catch (e) {
      error = errorText(e);
      await load(true);
    } finally {
      busy = false;
    }
  }

  function sendReply(e: SubmitEvent) {
    e.preventDefault();
    textErr = text.trim() ? '' : 'Write a reply.';
    if (textErr || !t) return;
    const body = text.trim();
    const inner = internal;
    act(async () => {
      await api.reply(t!.ref, body, inner);
      text = '';
      internal = false;
    }, inner ? 'Internal reply added. Only staff see it.' : 'Reply posted.');
  }

  function sendReport(e: SubmitEvent, kind: 'thread' | 'reply', id: string) {
    e.preventDefault();
    if (!t?.run) return;
    const run = t.run.short ?? t.run.id;
    act(async () => {
      await api.create({ type: 'post_report', run, title: `Report: ${reason}`, body: rNote.trim() || `Reported for ${reason}.`, target: { kind, id } });
      reporting = '';
      rNote = '';
    }, 'Report sent. Only the forum moderators see it, and you will get a Notice when it is decided.');
  }

  function changeStatus(e: SubmitEvent) {
    e.preventDefault();
    if (!t || !next) return;
    resErr = needsResolution(next) && !resolution.trim() ? 'Write the resolution. The author sees it.' : '';
    if (resErr) return;
    const to = next;
    const res = needsResolution(to) ? resolution.trim() : undefined;
    act(async () => {
      await api.status(t!.ref, to, res);
      resolution = '';
    }, `Status changed to ${statusName[to] ?? to}.`);
  }

  const mine = $derived(!!t && !!session.me && t.author.id === session.me.id);
  const isDiscussion = $derived(t?.type === 'discussion');
  const showDeadlines = $derived(!!t && (t.can.handle || mine));
  // The service gives a user id in an event; show a name where this page knows it.
  const name = (v: unknown) => {
    const id = String(v);
    if (t?.assignee?.id === id) return t.assignee.display_name;
    if (session.me?.id === id) return session.me.display_name;
    if (t?.author.id === id) return t.author.display_name;
    return /^[0-9a-f-]{36}$/.test(id) ? 'another handler' : id;
  };
  const action = (e: ForumEvent) =>
    e.action === 'status' ? `changed the status from ${statusName[String(e.detail.from)] ?? e.detail.from} to ${statusName[String(e.detail.to)] ?? e.detail.to}`
    : e.action === 'create' ? 'filed it'
    : e.action === 'assign' ? (e.detail.to ? `assigned it to ${name(e.detail.to)}` : 'removed the assignee')
    : e.action === 'reply_status' ? `set a reply to ${e.detail.to}`
    : e.action;
</script>

{#snippet reportForm(kind: 'thread' | 'reply', id: string)}
  <form class="mt-3 space-y-3 rounded-field border border-line bg-page p-3" onsubmit={(e) => sendReport(e, kind, id)}>
    <p class="text-[13px] font-semibold">Report this post</p>
    <p class="text-xs text-muted">Only the forum moderators see your report.</p>
    <label class="block">
      <span class="mb-1.5 block text-[13px] font-semibold">Reason</span>
      <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px]" bind:value={reason}>
        <option value="abuse">Abuse or disrespect</option>
        <option value="copyright">Copyright</option>
        <option value="privacy">Privacy</option>
        <option value="other">Something else</option>
      </select>
    </label>
    <Textarea label="Note (optional)" rows={3} bind:value={rNote} />
    <div class="flex flex-wrap gap-2">
      <Button variant="primary" type="submit" disabled={busy}>Send report</Button>
      <Button onclick={() => (reporting = '')}>Cancel</Button>
    </div>
  </form>
{/snippet}

<Page title={t?.title ?? (loading ? 'Thread' : 'Not found')}>
  {#if !session.me}
    <SignInNeeded />
  {:else if loading}
    <p class="text-sm text-muted">Loading...</p>
  {:else if !t}
    <Note tone="alert">{error}</Note>
    <a class="underline" href="/">Back to the discussions</a>
  {:else}
    <div class="flex flex-wrap items-center gap-2 text-sm">
      <span class="font-semibold tracking-wide text-maroon uppercase">{typeName[t.type]}</span>
      <span class="font-mono text-xs text-muted">{t.ref}</span>
      {#if t.run}<span class="text-muted">·</span><a class="text-[13px] underline" href={isDiscussion ? `/runs/${t.run.short ?? t.run.id}/discussions` : `${PLATFORM}/runs/${t.run.short ?? t.run.id}`}>{runName || t.run.short || 'Run'}</a>{/if}
    </div>

    {#if said}<Note tone="ok">{said}</Note>{/if}
    {#if error}<Note tone="alert">{error}</Note>{/if}

    <!-- Status, due dates and the resolution, in words, at the top (ui.md, Inside a thread). -->
    <section class="card rounded-card border border-line bg-card p-4 shadow-card" aria-label="Status">
      <dl class="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
        <div class="flex items-center gap-2"><dt class="text-muted">Status</dt><dd><ThreadStatus status={t.status} /></dd></div>
        {#if showDeadlines && t.assignee}<div class="flex gap-2"><dt class="text-muted">Handled by</dt><dd class="font-semibold">{t.assignee.display_name}</dd></div>{/if}
        {#if showDeadlines && t.ack_due_at}<div class="flex gap-2"><dt class="text-muted">Acknowledge by</dt><dd>{when(t.ack_due_at)}{t.acknowledged_at ? `, done ${when(t.acknowledged_at)}` : ''}</dd></div>{/if}
        {#if showDeadlines && t.due_at}<div class="flex items-center gap-2"><dt class="text-muted">Answer by</dt><dd class="flex flex-wrap items-center gap-2">{when(t.due_at)} <Due thread={t} /></dd></div>{/if}
        {#if t.audience}<div class="flex gap-2 sm:col-span-2"><dt class="text-muted">Who reads this</dt><dd>{t.audience}</dd></div>{/if}
      </dl>
      {#if t.resolution && showDeadlines}
        <div class="mt-3 rounded-field border-l-4 border-l-ok bg-ok-soft/50 px-3 py-2 text-sm" style="border-left: 4px solid var(--color-ok)">
          <p class="text-xs font-semibold text-ok">Resolution{t.resolved_at ? `, ${when(t.resolved_at)}` : ''}</p>
          <p>{t.resolution}</p>
        </div>
      {/if}
      {#if t.type === 'grievance' && mine}<p class="mt-3 text-xs text-muted">Only you and the Grievance Officer see this complaint.</p>{/if}
      {#if t.type === 'content_report' && mine}<p class="mt-3 text-xs text-muted">Only you and the authors of the Run see this report.</p>{/if}
      {#if t.type === 'post_report' && mine}<p class="mt-3 text-xs text-muted">Only you and the forum moderators see this report.</p>{/if}
    </section>

    <!-- The opening post -->
    <article class="card rounded-card border border-line bg-card p-4 shadow-card md:p-5" aria-label="Opening post by {t.author.display_name}">
      <header class="flex flex-wrap items-baseline gap-x-2 text-[13px]">
        <span class="font-bold text-ink">{t.author.display_name}</span>
        <span class="text-muted">{when(t.created_at)}{t.edited_at ? ', edited' : ''}</span>
      </header>
      {#if t.target}
        <blockquote class="mt-3 rounded-field bg-page px-3 py-2 text-sm text-muted" style="border-left: 4px solid var(--color-line)">
          <span class="block text-xs font-semibold">Reported {t.target.kind === 'reply' ? 'reply' : 'post'}</span>
          {t.target.excerpt ?? 'The post is not shown here.'}
        </blockquote>
      {/if}
      {#if t.subject}
        <p class="mt-3 text-[13px] text-muted">About {t.subject.type} <a class="font-mono underline" href={t.subject.type === 'item' && t.run ? `${PLATFORM}/runs/${t.run.short ?? t.run.id}/items/${t.subject.ref}` : undefined}>{t.subject.ref}</a></p>
      {/if}
      {#if editing}
        <form class="mt-3 space-y-3" onsubmit={(e) => { e.preventDefault(); act(async () => { await api.edit(t!.ref, { title: eTitle.trim(), body: eBody.trim() }); editing = false; }, 'Saved.'); }}>
          <Input label="Title" bind:value={eTitle} />
          <Textarea label="Message" bind:value={eBody} />
          <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Save</Button><Button onclick={() => (editing = false)}>Cancel</Button></div>
        </form>
      {:else}
        <p class="mt-2 text-[15px] whitespace-pre-line">{t.body}</p>
        <div class="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[13px]">
          {#if t.can.edit}<button class="font-semibold text-maroon underline" type="button" onclick={() => { eTitle = t!.title; eBody = t!.body; editing = true; }}>Edit</button>{/if}
          {#if t.can.withdraw}<button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.status(t!.ref, 'withdrawn'), 'Withdrawn.')}>Withdraw</button>{/if}
          {#if isDiscussion && !mine && t.run}<button class="text-muted underline hover:text-maroon" type="button" onclick={() => (reporting = t!.id)}>Report this post</button>{/if}
        </div>
        {#if reporting === t.id}{@render reportForm('thread', t.id)}{/if}
      {/if}
    </article>

    <!-- Replies, oldest first. Each is a labelled region (ui.md, Accessibility). -->
    <section aria-labelledby="replies-h" class="space-y-3">
      <h2 id="replies-h" class="text-base font-bold">{replies.length} {replies.length === 1 ? 'reply' : 'replies'}</h2>
      {#each replies as r (r.id)}
        <article
          class="rounded-card border p-4 md:p-5 {r.internal ? 'border-warn/40 bg-warn-soft/60' : 'card border-line bg-card shadow-card'}"
          aria-label="{r.internal ? 'Internal reply' : 'Reply'} by {r.author.display_name}"
        >
          <header class="flex flex-wrap items-baseline gap-x-2 text-[13px]">
            <span class="font-bold text-ink">{r.author.display_name}</span>
            <span class="text-muted">{when(r.created_at)}{r.edited_at ? ', edited' : ''}</span>
            {#if r.internal}<span class="ml-auto rounded-full bg-card px-2.5 py-0.5 text-xs font-semibold text-warn">Internal: only staff see this</span>{/if}
            {#if r.status !== 'visible'}<span class="ml-auto"><ThreadStatus status={r.status} /></span>{/if}
          </header>
          {#if r.status !== 'visible' && !t.can.handle}
            <p class="mt-2 text-sm text-muted italic">Removed by a moderator.</p>
          {:else}
            <p class="mt-2 text-[15px] whitespace-pre-line {r.status !== 'visible' ? 'text-muted line-through' : ''}">{r.body}</p>
          {/if}
          <div class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[13px]">
            {#if isDiscussion && t.can.handle && !r.internal}
              {#if r.status === 'visible'}
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r.id, 'hidden'), 'Reply hidden.')}>Hide</button>
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r.id, 'removed'), 'Reply removed.')}>Remove</button>
              {:else if r.status === 'hidden'}
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r.id, 'visible'), 'Reply shown again.')}>Show again</button>
              {/if}
            {/if}
            {#if isDiscussion && r.status === 'visible' && !r.internal && session.me && r.author.id !== session.me.id}
              <button class="text-muted underline hover:text-maroon" type="button" onclick={() => (reporting = r.id)}>Report this post</button>
            {/if}
          </div>
          {#if reporting === r.id}{@render reportForm('reply', r.id)}{/if}
        </article>
      {:else}
        <p class="text-sm text-muted">No replies yet.</p>
      {/each}
    </section>

    {#if t.can.reply}
      <form class="space-y-3 rounded-card border p-4 md:p-5 {internal ? 'border-warn/40 bg-warn-soft/60' : 'card border-line bg-card shadow-card'}" onsubmit={sendReply}>
        <Textarea label={internal ? 'Internal reply' : 'Your reply'} hint={internal ? 'Only staff see this.' : isDiscussion ? 'Everyone in this Run sees your reply.' : 'Everyone on this thread sees your reply.'} rows={4} maxlength={10000} error={textErr} bind:value={text} />
        {#if t.can.handle && !isDiscussion}
          <label class="flex items-center gap-2 text-sm"><input type="checkbox" class="size-4 accent-[var(--color-maroon)]" bind:checked={internal} />Internal reply (only staff see this)</label>
        {/if}
        <Button variant="primary" type="submit" disabled={busy}>{internal ? 'Add internal reply' : 'Post reply'}</Button>
      </form>
    {:else if !['open', 'in_progress'].includes(t.status)}
      <p class="text-sm text-muted">This thread is {statusName[t.status]?.toLowerCase() ?? t.status}, so it takes no more replies.</p>
    {/if}

    {#if t.can.handle}
      <section aria-labelledby="handler-h" class="card space-y-4 rounded-card border border-line bg-card p-4 shadow-card md:p-5" style="border-top: 4px solid var(--color-maroon)">
        <h2 id="handler-h" class="text-base font-bold">Handle this {typeName[t.type].toLowerCase()}</h2>
        {#if assignable(t)}
        <div class="flex flex-wrap items-center gap-2 text-sm">
          <span class="text-muted">Assignee:</span>
          <strong>{t.assignee?.display_name ?? 'Nobody yet'}</strong>
          {#if t.assignee?.id !== session.me.id}
            <Button disabled={busy} onclick={() => act(() => api.assign(t!.ref, session.me!.id), 'Assigned to you.')}>Assign to me</Button>
          {:else}
            <Button disabled={busy} onclick={() => act(() => api.assign(t!.ref, null), 'Unassigned.')}>Unassign</Button>
          {/if}
        </div>
        {/if}
        {#if nextStatuses(t).length}
          <form class="space-y-3" onsubmit={changeStatus}>
            <label class="block">
              <span class="mb-1.5 block text-[13px] font-semibold">Change the status</span>
              <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px]" bind:value={next}>
                <option value="">Choose</option>
                {#each nextStatuses(t) as s (s)}<option value={s}>{statusName[s]}</option>{/each}
              </select>
            </label>
            {#if needsResolution(next)}
              <Textarea label="Resolution" hint="The author sees it, and gets a Notice." rows={3} error={resErr} bind:value={resolution} />
            {/if}
            <Button variant="primary" type="submit" disabled={busy || !next}>Change status</Button>
          </form>
        {/if}
        {#if events.length}
          <div>
            <h3 class="text-sm font-bold">History</h3>
            <ol class="mt-2 space-y-1.5 text-[13px]">
              {#each events as e (e.id)}
                <li><span class="text-muted">{when(e.at)}</span>: <strong>{e.actor?.display_name ?? 'The system'}</strong> {action(e)}</li>
              {/each}
            </ol>
          </div>
        {/if}
      </section>
    {/if}
  {/if}
</Page>
