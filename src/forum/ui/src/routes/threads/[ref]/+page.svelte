<script lang="ts">
  // /threads/{ref} (ui.md, Screens): one screen for every type. The opening post,
  // the replies oldest first and a reply box; what shows depends on can (from the
  // service, per thread and per reply) and the type. Handlers also get the handler
  // panel and the history. A post report lets an infraction.record holder record
  // an infraction against the writer; an appeal lets its handler overturn it.
  import { page } from '$app/state';
  import { untrack } from 'svelte';
  import Page from '#lib/components/Page.svelte';
  import ThreadStatus from '#lib/components/ThreadStatus.svelte';
  import Due from '#lib/components/Due.svelte';
  import Textarea from '#lib/components/Textarea.svelte';
  import Input from '#lib/components/Input.svelte';
  import Button from '#lib/components/Button.svelte';
  import Note from '#lib/components/Note.svelte';
  import SignInNeeded from '#lib/components/SignInNeeded.svelte';
  import FilePicker from '#lib/components/FilePicker.svelte';
  import Files from '#lib/components/Files.svelte';
  import AudiencePicker from '#lib/components/AudiencePicker.svelte';
  import { api, errorText, when, PLATFORM } from '#lib/forum/api.ts';
  import { flash, session } from '#lib/forum/session.svelte.ts';
  import { assignable, isLive, MAX_PARTICIPANTS, needsResolution, nextStatuses, reasonName, statusName, typeName, type Attachment, type ForumEvent, type Infraction, type Person, type Reason, type Reply, type Thread } from '#lib/forum/types.ts';

  const ref = $derived(page.params.ref ?? '');
  let t = $state<Thread | null>(null);
  let replies: Reply[] = $state([]);
  let events: ForumEvent[] = $state([]);
  let runName = $state('');
  let loading = $state(true);
  let error = $state('');
  let said = $state('');
  let busy = $state(false);
  // The page asked for has no thread (404), not just a failed load.
  let missing = $state(false);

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
  let reason: Reason = $state('abuse');
  let rNote = $state('');
  // Edit one's own reply (within the edit window the service allows)
  let editingReply = $state('');
  let rText = $state('');
  let rErr = $state('');
  // Infractions: the one this grievance appeals, and those recorded from this report
  let appealed = $state<Infraction | null>(null);
  let fromReport: Infraction[] = $state([]);
  let recording = $state(false);
  let iReason: Reason = $state('abuse');
  let iBody = $state('');
  let iErr = $state('');
  let confirmOverturn = $state(false);
  // Files: the thread's and its replies'
  let files: Attachment[] = $state([]);
  let replyFile: File | null = $state(null);
  let postFile: File | null = $state(null);
  let addingFile = $state(false);
  let warn = $state('');
  // Invited people (handlers)
  let inviting = $state(false);
  let invited: Person[] = $state([]);
  // Handler panel
  let next = $state('');
  let resolution = $state('');
  let resErr = $state('');

  // Each load has a number: only the newest one fills the page, so a slow answer
  // for another thread, or for the person signed in before, never shows here.
  let seq = 0;
  async function load(quiet = false) {
    const n = ++seq;
    const at = ref;
    if (!quiet) loading = true;
    error = '';
    try {
      const got = await api.get(at);
      const [rs, fs, es, rn, ap, fr] = await Promise.all([
        api.replies(at),
        api.attachments(at).catch(() => []),
        got.can.handle ? api.events(at).catch(() => []) : [],
        got.run ? api.runName(got.run).then((r) => r.name ?? '') : '',
        got.infraction_id ? api.infraction(got.infraction_id).catch(() => null) : null,
        got.type === 'post_report' && got.reported_post?.author.id && session.caps.infraction_record
          ? api.infractions({ user: got.reported_post.author.id }).then((l) => l.filter((i) => i.report_id === got.id)).catch(() => [])
          : []
      ]);
      if (n !== seq) return;
      // One update: the thread, its replies, files and history all from this read.
      t = got;
      replies = rs;
      files = fs;
      events = es;
      runName = rn;
      appealed = ap;
      fromReport = fr;
      missing = false;
      next = '';
      confirmOverturn = false;
    } catch (e) {
      if (n !== seq) return;
      error = errorText(e);
      // After a change (quiet), keep what is shown, and what was typed, and say
      // why: a lost connection must not turn the page into "Not found".
      if (!quiet || !t) {
        t = null;
        missing = (e as { status?: number }).status === 404;
      }
    } finally {
      if (n === seq) loading = false;
    }
  }
  // Who and which thread the page (and its forms) are for.
  let shownFor = '';
  $effect(() => {
    if (!session.me) return;
    session.me.id;
    ref;
    // A message left by the form that sent here, shown once. untrack: reading
    // and clearing it must not run this again.
    untrack(() => {
      said = flash.tone === 'ok' ? flash.text : '';
      warn = flash.tone === 'alert' ? flash.text : '';
      flash.text = '';
      flash.tone = 'ok';
    });
    // Another thread, or someone else signed in: start with empty forms, so text
    // typed for one thread is never posted on another.
    const key = `${session.me.id} ${ref}`;
    if (key !== shownFor) {
      shownFor = key;
      inviting = false;
      addingFile = false;
      text = ''; internal = false; textErr = ''; replyFile = null; postFile = null;
      editing = false; editingReply = ''; reporting = ''; recording = false; resolution = ''; resErr = '';
      t = null;
    }
    polls = 0;
    load();
  });
  // A new file is "being checked" until the scanner is done: look again now and
  // then, every 2 seconds at first and then every 15.
  let polls = 0;
  $effect(() => {
    if (!files.some((f) => f.scan_status === 'pending')) return;
    const at = ref;
    const wait = polls++ < 10 ? 2000 : 15000;
    const id = setTimeout(async () => {
      const got = await api.attachments(at).catch(() => null);
      if (got && at === ref) files = got;
    }, wait);
    return () => clearTimeout(id);
  });
  // The service sends invited people as ids only. If Core gives no name, the
  // history (names) or their replies often have it.
  const known = $derived(new Map<string, string>([...replies.map((r) => [r.author.id, r.author.display_name] as [string, string]), ...events.flatMap((e) => Object.entries(e.names))]));
  const withName = (p: Person): Person => (/^User [0-9a-f]{6}$/.test(p.display_name) && known.get(p.id) ? { id: p.id, display_name: known.get(p.id)! } : p);
  const invitedNow = $derived((t?.participant_people ?? []).map(withName));
  const filesOf = (replyId: string | null) => files.filter((f) => f.reply_id === replyId);
  const canAttach = $derived(!!t && ['open', 'in_progress'].includes(t.status));

  // The reply just posted: shown even if the list read after it has not got it yet.
  let posted: Reply | null = null;
  async function act(what: () => Promise<unknown>, done: string) {
    if (busy) return;
    busy = true;
    error = '';
    said = '';
    posted = null;
    try {
      await what();
      await load(true);
      if (posted && t && !replies.some((r) => r.id === posted!.id)) replies = [...replies, posted];
      // Done, even if reading the page again failed: say both.
      if (done) said = error ? `${done} The page could not be loaded again: ${error}` : done;
      if (done && error) error = '';
    } catch (e) {
      // Load again (the thread may have changed), then show why it failed:
      // load() clears the error, so it is set after.
      const why = errorText(e);
      await load(true);
      error = why;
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
    const f = replyFile;
    warn = '';
    act(async () => {
      const r = await api.reply(t!.ref, body, inner);
      // Only now, once it is saved: a failed post keeps the text to send again.
      if (text.trim() === body) text = '';
      internal = false;
      replyFile = null;
      posted = r;
      // The reply stays even if its file fails.
      if (f) await api.attach(t!.ref, f, r.id).catch((e) => (warn = `Your reply was posted, but the file was not attached: ${errorText(e)}`));
    }, inner ? 'Internal reply added. Only staff see it.' : 'Reply posted.');
  }

  function sendPostFile(e: SubmitEvent) {
    e.preventDefault();
    const f = postFile;
    if (!t || !f) return;
    warn = '';
    act(async () => {
      await api.attach(t!.ref, f);
      postFile = null;
      addingFile = false;
    }, `${f.name} added. It can be downloaded once it is checked.`);
  }

  function saveInvited(e: SubmitEvent) {
    e.preventDefault();
    if (!t) return;
    const ids = invited.map((p) => p.id);
    act(async () => {
      await api.setParticipants(t!.ref, ids);
      inviting = false;
    }, ids.length ? `Saved. ${ids.length === 1 ? 'The invited person' : `The ${ids.length} invited people`} can now see this and reply.` : 'Saved. Nobody else is invited now.');
  }

  function sendReport(e: SubmitEvent, kind: 'thread' | 'reply', id: string) {
    e.preventDefault();
    if (!t?.run) return;
    const run = t.run.short ?? t.run.id;
    act(async () => {
      await api.create({ type: 'post_report', run, reason, title: `Report: ${reasonName[reason].toLowerCase()}`, body: rNote.trim() || `Reported for ${reasonName[reason].toLowerCase()}.`, target: { kind, id } });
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

  function saveReply(e: SubmitEvent, r: Reply) {
    e.preventDefault();
    rErr = rText.trim() ? '' : 'Write the reply.';
    if (rErr) return;
    const body = rText.trim();
    act(async () => {
      await api.editReply(r, body);
      editingReply = '';
    }, 'Reply saved.');
  }

  function recordInfraction(e: SubmitEvent) {
    e.preventDefault();
    if (!t?.reported_post) return;
    iErr = iBody.trim() ? '' : 'Say what the warning is for. The person sees it.';
    if (iErr) return;
    const n = { user_id: t.reported_post.author.id, report_id: t.id, reason: iReason, body: iBody.trim() };
    act(async () => {
      const i = await api.recordInfraction(n);
      recording = false;
      iBody = '';
      said = `Infraction ${i.ref} recorded. ${i.user.display_name} gets a Notice and may appeal it.`;
    }, '');
  }

  const mine = $derived(!!t && !!session.me && t.author.id === session.me.id);
  // The reply moderation the service allows (can.moderate); older builds send no can.
  const moderates = (r: Reply) => (r.can ? r.can.moderate : !!t?.can.handle && t?.type === 'discussion' && !r.internal);
  const isDiscussion = $derived(t?.type === 'discussion');
  const showDeadlines = $derived(!!t && (t.can.handle || mine));
  // An event names users by id; the service sends their names with it (names).
  const name = (e: ForumEvent, v: unknown) => {
    const id = String(v);
    if (e.names[id]) return e.names[id];
    if (session.me?.id === id) return 'you';
    if (t?.assignee?.id === id) return t.assignee.display_name;
    if (t?.author.id === id) return t.author.display_name;
    return /^[0-9a-f-]{36}$/.test(id) ? 'someone' : id;
  };
  const list = (e: ForumEvent, v: unknown) => (Array.isArray(v) ? v : []).map((x) => name(e, x));
  const replyWord: Record<string, string> = { visible: 'shown', hidden: 'hidden', removed: 'removed' };
  const action = (e: ForumEvent): string => {
    const d = e.detail;
    if (e.action === 'status') return `changed the status from ${statusName[String(d.from)] ?? d.from} to ${statusName[String(d.to)] ?? d.to}${d.resolution ? `: “${d.resolution}”` : ''}`;
    if (e.action === 'create') return 'filed it';
    if (e.action === 'assign') return d.to ? `assigned it to ${name(e, d.to)}${d.from ? ` (was ${name(e, d.from)})` : ''}` : 'removed the assignee';
    if (e.action === 'reply_status') return `set a reply to ${replyWord[String(d.to)] ?? d.to}`;
    if (e.action === 'participants') {
      const before = list(e, d.from), after = list(e, d.to);
      const added = after.filter((x) => !before.includes(x)), gone = before.filter((x) => !after.includes(x));
      return [added.length ? `invited ${added.join(', ')}` : '', gone.length ? `removed ${gone.join(', ')}` : ''].filter(Boolean).join(' and ') || 'changed who takes part';
    }
    if (e.action === 'reply') return 'replied';
    return e.action.replaceAll('_', ' ');
  };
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

<Page title={t?.title ?? (loading || !missing ? 'Thread' : 'Not found')}>
  {#if !session.me}
    <SignInNeeded />
  {:else if loading}
    <p class="text-sm text-muted">Loading...</p>
  {:else if !t}
    <Note tone="alert">{error}</Note>
    {#if !missing}<Button onclick={() => load()}>Try again</Button>{/if}
    <a class="underline" href="/">Back to the discussions</a>
  {:else}
    <div class="flex flex-wrap items-center gap-2 text-sm">
      <span class="font-semibold tracking-wide text-maroon uppercase">{typeName[t.type]}</span>
      <span class="font-mono text-xs text-muted">{t.ref}</span>
      {#if t.run}<span class="text-muted">·</span><a class="text-[13px] underline" href={isDiscussion ? `/runs/${t.run.short ?? t.run.id}/discussions` : `${PLATFORM}/runs/${t.run.short ?? t.run.id}`}>{runName || t.run.short || 'Run'}</a>{/if}
    </div>

    {#if said}<Note tone="ok">{said}</Note>{/if}
    {#if error}<Note tone="alert">{error}</Note>{/if}
    {#if warn}<Note tone="alert">{warn}</Note>{/if}

    <!-- Status, due dates and the resolution, in words, at the top (ui.md, Inside a thread). -->
    <section class="card rounded-card border border-line bg-card p-4 shadow-card" aria-label="Status">
      <dl class="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
        <div class="flex items-center gap-2"><dt class="text-muted">Status</dt><dd><ThreadStatus status={t.status} /></dd></div>
        {#if showDeadlines && t.assignee}<div class="flex gap-2"><dt class="text-muted">Handled by</dt><dd class="font-semibold">{t.assignee.display_name}</dd></div>{/if}
        {#if showDeadlines && t.ack_due_at}<div class="flex gap-2"><dt class="text-muted">Acknowledge by</dt><dd>{when(t.ack_due_at)}{t.acknowledged_at ? `, done ${when(t.acknowledged_at)}` : ''}</dd></div>{/if}
        {#if showDeadlines && t.due_at}<div class="flex items-center gap-2"><dt class="text-muted">Answer by</dt><dd class="flex flex-wrap items-center gap-2">{when(t.due_at)} <Due thread={t} /></dd></div>{/if}
        {#if t.type === 'staff_note'}<div class="flex gap-2 sm:col-span-2"><dt class="shrink-0 text-muted">Who reads this</dt><dd>{t.audience.length ? t.audience.map((a) => a.display_name).join(', ') : 'Staff who read notes'}{t.audience.length ? ', and staff who read notes' : ''}</dd></div>{/if}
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
          <span class="block text-xs font-semibold">Reported {t.target.kind === 'reply' ? 'reply' : 'post'}{t.reported_post ? `, written by ${t.reported_post.author.display_name}${t.reported_post.posted_at ? ` on ${when(t.reported_post.posted_at)}` : ''}` : ''}</span>
          {#if t.reported_post?.title}<span class="block font-semibold text-ink">{t.reported_post.title}</span>{/if}
          <span class="whitespace-pre-line">{t.target.excerpt ?? (t.can.handle ? 'The post is no longer there.' : 'Only the moderators see the reported post.')}</span>
        </blockquote>
      {/if}
      {#if t.infraction_id}
        <div class="mt-3 rounded-field bg-page px-3 py-2 text-sm" style="border-left: 4px solid var(--color-gold)">
          <p class="text-xs font-semibold text-muted">Appeal against an infraction</p>
          {#if appealed}
            <p><span class="font-mono text-xs">{appealed.ref}</span> · {reasonName[appealed.reason]} · recorded {when(appealed.created_at)} by {appealed.recorded_by.display_name} · <strong>{appealed.status === 'active' ? 'Active' : `Overturned${appealed.overturned_at ? ` ${when(appealed.overturned_at)}` : ''}`}</strong></p>
            <p class="mt-1 whitespace-pre-line">{appealed.body}</p>
          {:else}
            <p class="text-muted">The infraction is not shown here.</p>
          {/if}
        </div>
      {/if}
      {#if t.subject}
        {#if t.subject.type === 'run' && t.run && (t.subject.ref === t.run.id || t.subject.ref === t.run.short)}
          <p class="mt-3 text-[13px] text-muted">About this Run</p>
        {:else}
          <p class="mt-3 text-[13px] text-muted">About {t.subject.type} <a class="font-mono underline" href={t.subject.type === 'item' && t.run ? `${PLATFORM}/runs/${t.run.short ?? t.run.id}/items/${t.subject.ref}` : undefined}>{t.subject.ref}</a></p>
        {/if}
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
      <Files files={filesOf(null)} label="Files on the opening post" />
      {#if mine && canAttach && !editing}
        {#if addingFile}
          <form class="mt-3 space-y-3 rounded-field border border-line bg-page p-3" onsubmit={sendPostFile}>
            <FilePicker bind:file={postFile} label="Add a file" />
            <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy || !postFile}>Add the file</Button><Button onclick={() => { addingFile = false; postFile = null; }}>Cancel</Button></div>
          </form>
        {:else}
          <button class="mt-3 text-[13px] font-semibold text-maroon underline" type="button" onclick={() => (addingFile = true)}>Add a file</button>
        {/if}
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
          {:else if editingReply === r.id}
            <form class="mt-2 space-y-2" onsubmit={(e) => saveReply(e, r)}>
              <Textarea label="Edit your reply" rows={3} maxlength={10000} error={rErr} oninput={() => (rErr = '')} bind:value={rText} />
              <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Save reply</Button><Button onclick={() => (editingReply = '')}>Cancel</Button></div>
            </form>
          {:else}
            <p class="mt-2 text-[15px] whitespace-pre-line {r.status !== 'visible' ? 'text-muted line-through' : ''}">{r.body}</p>
          {/if}
          <div class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[13px]">
            {#if r.can?.edit && editingReply !== r.id}
              <button class="font-semibold text-maroon underline" type="button" onclick={() => { rText = r.body; rErr = ''; editingReply = r.id; }}>Edit</button>
            {/if}
            {#if moderates(r)}
              {#if r.status === 'visible'}
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r, 'hidden'), 'Reply hidden.')}>Hide</button>
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r, 'removed'), 'Reply removed. This cannot be undone.')}>Remove</button>
              {:else if r.status === 'hidden'}
                <button class="font-semibold text-maroon underline" type="button" disabled={busy} onclick={() => act(() => api.replyStatus(r, 'visible'), 'Reply shown again.')}>Show again</button>
              {/if}
            {/if}
            {#if isDiscussion && r.status === 'visible' && !r.internal && session.me && r.author.id !== session.me.id}
              <button class="text-muted underline hover:text-maroon" type="button" onclick={() => (reporting = r.id)}>Report this post</button>
            {/if}
          </div>
          {#if r.status === 'visible' || t.can.handle}<Files files={filesOf(r.id)} label="Files on this reply" />{/if}
          {#if reporting === r.id}{@render reportForm('reply', r.id)}{/if}
        </article>
      {:else}
        <p class="text-sm text-muted">No replies yet.</p>
      {/each}
    </section>

    {#if t.can.reply}
      <form class="space-y-3 rounded-card border p-4 md:p-5 {internal ? 'border-warn/40 bg-warn-soft/60' : 'card border-line bg-card shadow-card'}" onsubmit={sendReply}>
        <Textarea label={internal ? 'Internal reply' : 'Your reply'} hint={internal ? 'Only staff see this.' : isDiscussion ? 'Everyone in this Run sees your reply.' : 'Everyone on this thread sees your reply.'} rows={4} maxlength={10000} error={textErr} oninput={() => (textErr = '')} bind:value={text} />
        {#if t.can.handle && !isDiscussion && t.type !== 'staff_note'}
          <label class="flex items-center gap-2 text-sm"><input type="checkbox" class="size-4 accent-[var(--color-maroon)]" bind:checked={internal} />Internal reply (only staff see this)</label>
        {/if}
        {#if canAttach}<FilePicker bind:file={replyFile} />{/if}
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
              <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px]" bind:value={next} onchange={() => (resErr = '')}>
                <option value="">Choose</option>
                {#each nextStatuses(t) as s (s)}<option value={s}>{statusName[s]}</option>{/each}
              </select>
            </label>
            {#if needsResolution(next)}
              <Textarea label="Resolution" hint="The author sees it, and gets a Notice." rows={3} error={resErr} oninput={() => (resErr = '')} bind:value={resolution} />
            {/if}
            <Button variant="primary" type="submit" disabled={busy || !next}>Change status</Button>
          </form>
        {/if}
        {#if assignable(t)}
          <div class="space-y-2 rounded-field border border-line bg-page p-3">
            <h3 class="text-sm font-bold">Invited people</h3>
            {#if inviting}
              <form class="space-y-3" onsubmit={saveInvited}>
                <AudiencePicker
                  bind:value={invited}
                  run={t.run?.short ?? t.run?.id ?? ''}
                  legend="Who is invited"
                  help="Invited people can see this {typeName[t.type].toLowerCase()} and reply, but not internal replies. They get a Notice."
                  max={MAX_PARTICIPANTS}
                  exclude={{
                    [t.author.id]: `${t.author.display_name} filed it, so already takes part.`,
                    ...(t.reported_post?.author.id ? { [t.reported_post.author.id]: 'The person the report is about cannot be invited.' } : {}),
                    ...(session.me ? { [session.me.id]: 'You already handle it.' } : {})
                  }}
                />
                <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Save who is invited</Button><Button onclick={() => (inviting = false)}>Cancel</Button></div>
              </form>
            {:else}
              {#if invitedNow.length}
                <ul class="flex flex-wrap gap-2 text-[13px]" aria-label="Invited people">
                  {#each invitedNow as p (p.id)}<li class="rounded-full border border-line bg-card px-3 py-1">{p.display_name}</li>{/each}
                </ul>
              {:else}
                <p class="text-[13px] text-muted">Nobody is invited. Invite someone who can help, such as a Run author (at most {MAX_PARTICIPANTS}).</p>
              {/if}
              <Button disabled={busy} onclick={() => { invited = invitedNow.map((p) => ({ ...p })); inviting = true; }}>{invitedNow.length ? 'Change who is invited' : 'Invite people'}</Button>
            {/if}
          </div>
        {/if}
        {#if appealed && appealed.status === 'active' && isLive(t) && appealed.recorded_by.id !== session.me.id}
          <div class="space-y-2 rounded-field border border-line bg-page p-3">
            <h3 class="text-sm font-bold">The infraction</h3>
            <p class="text-[13px]">If the appeal is right, overturn {appealed.ref}. It stays on record as overturned, and {appealed.user.display_name} and whoever recorded it get a Notice. This cannot be undone.</p>
            {#if confirmOverturn}
              <div class="flex flex-wrap gap-2">
                <Button variant="primary" disabled={busy} onclick={() => act(async () => { await api.overturn(appealed!.id); }, `Infraction ${appealed!.ref} overturned. Resolve the appeal to tell ${appealed!.user.display_name}.`)}>Yes, overturn it</Button>
                <Button onclick={() => (confirmOverturn = false)}>Cancel</Button>
              </div>
            {:else}
              <Button onclick={() => (confirmOverturn = true)}>Overturn the infraction</Button>
            {/if}
          </div>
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

    {#if t.type === 'post_report' && t.reported_post?.author.id && t.reported_post.author.id !== session.me.id && session.caps.infraction_record && !mine}
      <section aria-labelledby="inf-h" class="card space-y-3 rounded-card border border-line bg-card p-4 shadow-card md:p-5">
        <h2 id="inf-h" class="text-base font-bold">Infraction</h2>
        {#each fromReport as i (i.id)}
          <p class="text-sm"><span class="font-mono text-xs">{i.ref}</span> against {i.user.display_name}: {reasonName[i.reason]}, recorded {when(i.created_at)} by {i.recorded_by.display_name}. <strong>{i.status === 'active' ? 'Active' : 'Overturned'}</strong></p>
        {/each}
        {#if recording}
          <form class="space-y-3" onsubmit={recordInfraction}>
            <p class="text-[13px]">A warning on record against <strong>{t.reported_post.author.display_name}</strong>, the writer of the reported post. They get a Notice and may appeal it to the Grievance Officer.</p>
            <label class="block">
              <span class="mb-1.5 block text-[13px] font-semibold">Reason</span>
              <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px]" bind:value={iReason}>
                {#each Object.entries(reasonName) as [k, v] (k)}<option value={k}>{v}</option>{/each}
              </select>
            </label>
            <Textarea label="What it is for" hint="The person sees this." rows={3} maxlength={10000} error={iErr} oninput={() => (iErr = '')} bind:value={iBody} />
            <div class="flex gap-2"><Button variant="primary" type="submit" disabled={busy}>Record infraction</Button><Button onclick={() => (recording = false)}>Cancel</Button></div>
          </form>
        {:else if fromReport.some((i) => i.status === 'active')}
          <p class="text-[13px] text-muted">An infraction from this report is active, so no second one is offered.</p>
        {:else}
          <Button onclick={() => { recording = true; iErr = ''; }}>Record an infraction</Button>
        {/if}
      </section>
    {/if}
  {/if}
</Page>
