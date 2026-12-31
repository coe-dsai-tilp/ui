<script lang="ts">
  import { away } from '#lib/live/away.svelte.ts';
  // A save or an action can end after the person left this page: see away().
  const leave = away();
  // GET /runs/{run} (with its ETag), PATCH /runs/{run} with If-Match, and the
  // state actions POST /runs/{run}/submit|approve|reject|archive|suspend|restore
  // (api.md 5.4). The API checks the permission and the status of each action;
  // its answer is shown as it comes.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Select from '#lib/components/Select.svelte';
  import { ApiError, fieldErrors, message, latestRead, authSnapshot, currentAuth, request } from '#lib/api/client.ts';
  import { isStaff, may, mayManage, session } from '#lib/api/session.svelte.ts';
  import { say, time, withOffset } from '#lib/stub/db.svelte.ts';
  import type { Run } from '#lib/api/schema.ts';

  let { id }: { id: string } = $props();
  let run: Run | null = $state(null);
  let etag: string | null = $state(null);
  let loading = $state(true);
  let error = $state('');
  let missing = $state(false);
  let busy = $state(false);
  let reason = $state('');
  let errors: Record<string, string> = $state({});
  let form = $state({ name: '', starts_at: '', ends_at: '', enrol_opens_at: '', enrol_closes_at: '', capacity: '', access_mode: 'closed', access_audience: 'all' });
  const dates = ['enrol_opens_at', 'enrol_closes_at', 'starts_at', 'ends_at'] as const;

  // Which action each status may take (api.md 5.4). The API has the last word.
  const label: Record<string, string> = { submit: 'Submit for approval', approve: 'Approve', reject: 'Send back to draft', archive: 'Archive', suspend: 'Take down', restore: 'Restore' };
  const from: Record<string, string[]> = {
    submit: ['draft'],
    approve: ['draft', 'submitted'],
    reject: ['submitted'],
    archive: ['closed'],
    suspend: ['submitted', 'scheduled', 'enrolling', 'running', 'closed', 'archived'],
    restore: ['suspended']
  };
  const need: Record<string, string> = { submit: 'run.submit', approve: 'run.approve', reject: 'run.reject', archive: 'run.write', suspend: 'run.takedown', restore: 'run.restore' };
  const needsReason = ['reject', 'suspend', 'restore'];
  const open = $derived(run ? Object.keys(label).filter((a) => from[a].includes(run!.status) && may(need[a], run!)) : []);

  type Form = typeof form;
  const fromRun = (r: Run): Form => ({
    name: r.name,
    starts_at: r.starts_at ?? '',
    ends_at: r.ends_at ?? '',
    enrol_opens_at: r.enrol_opens_at ?? '',
    enrol_closes_at: r.enrol_closes_at ?? '',
    capacity: r.capacity === null ? '' : String(r.capacity),
    access_mode: r.access_mode,
    access_audience: r.access_audience ?? 'all'
  });
  // The fields are disabled while a save or an action is out, so nothing is
  // typed meanwhile: after the reload the whole form takes the server's values,
  // and a colleague's change is never sent back as an edit.
  function fill(r: Run) {
    Object.assign(form, fromRun(r));
  }
  const fieldName: Record<keyof Form, string> = { name: 'name', starts_at: 'starts at', ends_at: 'ends at', enrol_opens_at: 'enrol opens at', enrol_closes_at: 'enrol closes at', capacity: 'capacity', access_mode: 'access mode', access_audience: 'audience' };
  const shown = (v: string) => (v === '' ? 'empty' : v);
  // What a field means, not how it was typed: a date is its instant (so
  // 2027-02-01T05:30:00Z and 2027-02-01T11:00:00+05:30 are the same), a name and a
  // capacity are trimmed, and the audience counts only when the run is not closed.
  const isDate = (k: keyof Form): k is (typeof dates)[number] => (dates as readonly string[]).includes(k);
  function meaning(f: Form, k: keyof Form): string | number | null {
    if (isDate(k)) return f[k] ? time(f[k]) : null;
    if (k === 'name') return f.name.trim();
    if (k === 'capacity') return f.capacity.trim() ? Number(f.capacity.trim()) : null;
    if (k === 'access_audience') return f.access_mode === 'closed' ? null : f.access_audience;
    return f[k];
  }
  const same = (a: Form, b: Form, k: keyof Form) => meaning(a, k) === meaning(b, k);

  const reads = latestRead();
  // Whether the run was read: a caller may need to say that it was not.
  async function refresh(): Promise<boolean> {
    const current = reads.start();
    loading = true;
    error = '';
    missing = false;
    try {
      const reply = await request<Run>('GET', `/runs/${encodeURIComponent(id)}`);
      if (!current()) return false;
      run = reply.data;
      etag = reply.etag;
      fill(reply.data);
      error = '';
      missing = false;
      return true;
    } catch (e) {
      if (!current()) return false;
      if (e instanceof ApiError && e.status === 404) missing = true;
      else error = message(e);
      return false;
    } finally {
      if (current()) loading = false;
    }
  }

  $effect(() => {
    id;
    reason = '';
    errors = {};
    if (session.me && isStaff()) refresh();
    return () => reads.invalidate();
  });

  async function act(a: string) {
    if (!run || busy || !open.includes(a)) return;
    const auth = authSnapshot();
    const route = id;
    const here = leave.at();
    const stillHere = () => here() && currentAuth(auth) && id === route;
    errors = needsReason.includes(a) && !reason.trim() ? { reason: 'A reason is required for this action.' } : {};
    if (errors.reason) return say(`422 validation: ${errors.reason}`);
    const why = reason;
    const what = `${label[a]} (${run.short})`;
    busy = true;
    try {
      await request('POST', `/runs/${run.id}/${a}`, needsReason.includes(a) ? { body: { reason: why.trim() } } : {});
      if (!stillHere()) return;
      say(`${label[a]}: done.`);
      if (reason === why) reason = '';
      await refresh();
    } catch (e) {
      // Moved to another page meanwhile: still say that it failed, and for which run.
      if (!stillHere()) {
        leave.tell(`${what} failed: ${message(e)}`, auth, id !== route);
        return;
      }
      errors = fieldErrors(e);
      say(message(e));
    } finally {
      busy = false;
    }
  }

  // Only the fields that changed are sent (merge patch).
  async function save() {
    if (!run || busy || !may('run.write', run)) return;
    if (!etag) return say('Cannot save without a current ETag. Reload the run first.');
    const auth = authSnapshot();
    const route = id;
    const here = leave.at();
    const stillHere = () => here() && currentAuth(auth) && id === route;
    const e: Record<string, string> = {};
    if (!form.name.trim()) e.name = 'A name is required.';
    for (const k of dates) if (form[k] && !withOffset(form[k])) e[k] = 'Give a date and time with its offset, like 2027-01-05T09:00:00+05:30.';
    const after = (a: (typeof dates)[number], b: (typeof dates)[number]) => form[a] && form[b] && !e[a] && !e[b] && time(form[b]) <= time(form[a]);
    if (after('enrol_opens_at', 'enrol_closes_at')) e.enrol_closes_at = 'Enrolment must close after it opens.';
    if (after('starts_at', 'ends_at')) e.ends_at = 'The run must end after it starts.';
    const cap = form.capacity.trim();
    if (cap && (!/^\d+$/.test(cap) || !Number.isSafeInteger(Number(cap)))) e.capacity = 'Capacity must be a non-negative whole number, or empty for no limit.';
    errors = e;
    if (Object.keys(e).length) return say(`422 validation: ${Object.keys(e).length} field(s) need fixing.`);

    const body: Record<string, unknown> = {};
    if (form.name.trim() !== run.name) body.name = form.name.trim();
    // A date typed again with another offset, for the same instant, is not a change.
    for (const k of dates) if ((form[k] ? time(form[k]) : null) !== (run[k] ? time(run[k]) : null)) body[k] = form[k] || null;
    const capacity = cap ? Number(cap) : null;
    if (capacity !== run.capacity) body.capacity = capacity;
    if (form.access_mode !== run.access_mode) body.access_mode = form.access_mode;
    const audience = form.access_mode === 'closed' ? null : form.access_audience;
    if (audience !== run.access_audience) body.access_audience = audience;
    if (!Object.keys(body).length) return say('Nothing changed.');

    const started = fromRun(run);
    const mine = { ...form };
    const what = `Settings of ${run.short}`;
    busy = true;
    try {
      const before = run.status;
      const reply = await request<Run>('PATCH', `/runs/${run.id}`, { body, ifMatch: etag, mergePatch: true });
      if (!stillHere()) return;
      say(`Saved.${reply.data.status !== before ? ` The new dates moved the status to ${reply.data.status}.` : ''}`);
      await refresh();
    } catch (err) {
      if (!stillHere()) {
        leave.tell(`${what} were not saved: ${message(err)}`, auth, id !== route);
        return;
      }
      errors = fieldErrors(err);
      // 412: the run changed since it was read (someone else saved, or an earlier
      // save of this user went through though its answer was lost). Load the
      // current version and say, field by field, what is not saved yet.
      if (err instanceof ApiError && err.status === 412) {
        const changed = (Object.keys(started) as (keyof Form)[]).filter((k) => !same(mine, started, k));
        const loaded = await refresh();
        // Moved to another page, or signed out, while it loaded: the next page gets
        // a message that stands on its own, and another person gets none.
        if (!stillHere()) {
          leave.tell(`${what} were not saved: the run was changed by someone else first. Open it again to see the current version.`, auth, id !== route);
          return;
        }
        if (!loaded) {
          say(`412 precondition-failed: the run was changed by someone else first, and their version could not be loaded${error ? ` (${error})` : ''}. Reload the page before saving again.`);
        } else {
          // A field that now holds what was typed is saved already: not listed as lost.
          // Compared by meaning, as the server may give a date back in another offset.
          const lost = changed.filter((k) => !same(mine, form, k));
          const list = lost.map((k) => `${fieldName[k]} (you typed ${shown(mine[k])}, now ${shown(form[k])})`).join('; ');
          if (changed.length && !lost.length) say('Saved already: the run has the values you typed. An earlier save went through.');
          else say(`412 precondition-failed: the run was changed by someone else first. The current version is loaded, so your changes were not saved${list ? `: ${list}` : ''}. Make them again and save.`);
        }
      } else say(message(err));
    } finally {
      busy = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/runs/{id}">Sign in</a> to manage this run.</p></Page>
{:else if !isStaff()}
  <Page title="403 forbidden"><p>This page is for staff who work on runs.</p></Page>
{:else if loading}
  <Page title="Manage run"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if error || !run}
  <Page title="Manage run"><p role="alert">{error}</p></Page>
{:else if !mayManage(run)}
  <Page title="403 forbidden"><p>You do not have a staff permission for this run.</p></Page>
{:else}
  <Page title="Manage: {run.name}" scenarios="04a, 12, 14">
    <p><a class="underline" href="/staff/runs">All runs</a> / {run.course.title} / {run.short}</p>
    <Box title="Status: {run.status}">
      <p>Revision {run.current_rev ?? 'none'}. <a class="btn-ghost" href="/staff/runs/{run.id}/revisions">Revisions</a> · <a class="underline" href="/runs/{run.id}">Learner view</a></p>
      {#if open.length}
        {#if open.some((a) => needsReason.includes(a))}
          <Input label="Reason (needed to send back, take down or restore)" bind:value={reason} error={errors.reason} />
        {/if}
        <div class="sticky-actions flex flex-wrap gap-2">
          {#each open as a (a)}
            <Button variant={a === 'approve' || a === 'submit' ? 'primary' : 'secondary'} onclick={() => act(a)} disabled={busy}>{label[a]}</Button>
          {/each}
        </div>
        <p class="text-sm">The API answers each action by your permission at this run; a refusal is shown above.</p>
      {:else}
        <p class="text-sm">No state action is open to you in this status.</p>
      {/if}
    </Box>
    {#if may('run.write', run)}
      <Box title="Settings">
        <Input label="Name" bind:value={form.name} error={errors.name} disabled={busy} />
        <fieldset class="grid gap-x-4 gap-y-2 md:grid-cols-2">
          <legend class="mb-2 font-bold">Dates (IST, +05:30)</legend>
          {#each dates as k (k)}<Input label={k.replaceAll('_', ' ')} bind:value={form[k]} error={errors[k]} placeholder="2027-01-05T09:00:00+05:30" disabled={busy} />{/each}
          <p class="text-sm md:col-span-2">Leave "ends at" empty for a self-paced run.</p>
        </fieldset>
        <div class="grid gap-x-4 gap-y-2 md:grid-cols-3">
          <Input label="Capacity (empty for no limit)" type="text" inputmode="numeric" bind:value={form.capacity} error={errors.capacity} disabled={busy} />
          <Select label="Access mode" options={['open', 'preview', 'closed']} bind:value={form.access_mode} disabled={busy} />
          {#if form.access_mode !== 'closed'}<Select label="Audience" options={['all', 'run_auditor']} bind:value={form.access_audience} disabled={busy} />{/if}
        </div>
        {#if !etag}<p role="alert">A current ETag is required before saving. Reload this page.</p>{/if}
        <Button onclick={save} disabled={busy || !etag}>Save</Button>
      </Box>
    {/if}
  </Page>
{/if}
