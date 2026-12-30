<script lang="ts">
  import { error } from '@sveltejs/kit';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Check from '#lib/components/Check.svelte';
  import Table from '#lib/components/Table.svelte';
  import Guard from '#lib/components/Guard.svelte';
  import { audit, canSeeRun, db, failJob, findRun, me, recordItemSchedule, runItems, say, time } from '#lib/stub/db.svelte.ts';
  import { now } from '#lib/stub/data.ts';

  const run = $derived(findRun(page.params.id ?? '') ?? error(404, 'No such run'));
  // runItems() applies this Run's saved schedule to its items (audit U40).
  const list = $derived(runItems(run));
  // Revisions and jobs are kept per Run in the stub store, so another Run never shows them,
  // and the history survives leaving the page (api.md 5.5, audit U41).
  const revisions = $derived(db.revisions[run.id] ?? []);
  const queue = $derived(db.jobs.filter((j) => j.run === run.id));
  let note = $state('');
  let commit = $state('');
  let drop = $state(false);
  let breaks = $state(false);
  // One message per field, tied to its input (scenario 10, audit U22).
  let errors: Record<string, string> = $state({});
  let times: Record<string, { starts_at: string; ends_at: string }> = $state({});
  // The boxes show IST. datetime-local has no offset, so +05:30 is added when saving (api.md section 1, audit U18).
  const ist = (v: string) => (v.length === 16 ? `${v}:00+05:30` : `${v}+05:30`);
  const toIST = (value: string | null | undefined) => value ? new Date(Date.parse(value) + 330 * 60_000).toISOString().slice(0, 16) : '';
  const slot = (id: string) => {
    const item = list.find(i => i.item_id === id);
    return times[id] ??= { starts_at: toIST(item?.starts_at), ends_at: toIST(item?.ends_at) };
  };
  // Stub mode only: in live mode there is no stub run to read (and reading it would throw 404).
  $effect.pre(() => { if (!live) list.forEach((i) => slot(i.item_id)); });

  // POST /runs/{run}/revisions
  function append(kind: 'bundle' | 'forge' | 'schedule') {
    errors = {};
    // A schedule patch copies the current revision, so there must be one (api.md flow 2).
    if (kind === 'schedule' && !run.current_rev) return say('409 invalid-transition: build a revision before changing the schedule.');
    if (!note.trim()) {
      errors = { note: 'A note is required.' };
      return say('422 validation: a note is required.');
    }
    if (kind === 'forge' && !/^[0-9a-f]{40}$/.test(commit)) {
      errors = { commit: 'Give a full 40 character commit SHA on a protected branch.' };
      return say('422 validation: give a full 40 character commit SHA on a protected branch.');
    }
    if (drop) return say('409 item-ids-in-use: a used item is missing. Mark it hidden instead.');
    if (breaks && kind !== 'schedule') {
      failJob(run, 'revision.build', 'manifest.json: item a3f-0b4-03 has no title');
      note = '';
      return say('The build failed and was rolled back. No new revision. See Jobs and your notices.');
    }
    if (kind === 'schedule') {
      const bad = Object.entries(times).filter(([id]) => list.some((i) => i.item_id === id)).find(([, t]) => t.starts_at && t.ends_at && time(ist(t.ends_at)) <= time(ist(t.starts_at)));
      if (bad) {
        errors = { [`end-${bad[0]}`]: 'Ends before it starts.' };
        return say(`422 validation: ${bad[0]} ends before it starts.`);
      }
    }
    // The next number follows the highest revision kept, so a number is never used twice (audit U41).
    const next = Math.max(run.current_rev ?? 0, ...revisions.map((r) => r.rev_no)) + 1;
    run.current_rev = next;
    // A schedule change is kept per Run, with its history (audit U40).
    if (kind === 'schedule') recordItemSchedule(run, Object.fromEntries(Object.entries(times).map(([id, t]) => [id, { starts_at: t.starts_at ? ist(t.starts_at) : null, ends_at: t.ends_at ? ist(t.ends_at) : null }])));
    db.revisions[run.id] ??= [];
    db.revisions[run.id].unshift({ rev_no: next, at: now, by: me()?.display_name ?? 'you', note });
    db.jobs.unshift({ id: `job-${run.code}-${next}`, run: run.id, kind: 'revision.build', status: 'queued', warnings: '' });
    audit('revision.append', `run ${run.short}`, { rev_no: next, kind });
    say(kind === 'schedule' ? `201 revision ${next}.` : `202 build queued for revision ${next}.`);
    note = '';
  }

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveRevisions from '#lib/live/Revisions.svelte';
</script>

{#if live}
  <LiveRevisions id={page.params.id ?? ''} />
{:else}


{#if !canSeeRun(run)}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else}
<Page title="Content: {run.name}" scenarios="04a, 10, 14">
  <Guard need="revision.append">
    <p><a class="btn-ghost" href="/staff/runs/{run.id}">Back to the run</a></p>
    <Input label="Revision note (what changed and why)" bind:value={note} error={errors.note} />
    <Box title="Upload a ZIP">
      <label class="block text-sm">Course bundle <input type="file" accept=".zip" /></label>
      <p class="text-sm">Sent in parts. Checked for unsafe paths, size, file types, malware and accessibility.</p>
      <Check label="Prototype: this bundle drops an item learners have used" bind:checked={drop} />
      <Check label="Prototype: this build fails" bind:checked={breaks} />
      <Button variant="primary" onclick={() => append('bundle')}>Upload and build</Button>
    </Box>
    <Box title="Build from the repository">
      <Input label="Commit SHA" bind:value={commit} error={errors.commit} />
      <Button onclick={() => append('forge')}>Build commit</Button>
    </Box>
    <Box title="Schedule (IST, +05:30 is added when saved)">
      {#if run.current_rev}
        <Table caption="Item schedule" head={['Item', 'Flags', 'Starts', 'Ends']}>
          {#each list as i (i.item_id)}
            <tr>
              <td>{i.item_id} {i.title}</td>
              <td>{[i.flags.teaser && 'teaser', i.flags.preview && 'preview', i.flags.hidden && 'hidden'].filter(Boolean).join(', ')}</td>
              {#if times[i.item_id]}
                <td><input class="border" aria-label="Start of {i.title}" type="datetime-local" bind:value={times[i.item_id].starts_at} /></td>
                <td>
                  <input class="border" aria-label="End of {i.title}" type="datetime-local" bind:value={times[i.item_id].ends_at} aria-invalid={errors[`end-${i.item_id}`] ? 'true' : undefined} aria-describedby={errors[`end-${i.item_id}`] ? `end-error-${i.item_id}` : undefined} />
                  {#if errors[`end-${i.item_id}`]}<p id="end-error-{i.item_id}" class="text-sm font-bold">Error: {errors[`end-${i.item_id}`]}</p>{/if}
                </td>
              {/if}
            </tr>
          {/each}
        </Table>
        <p class="text-sm">Teaser and preview flags come from the bundle manifest.</p>
        <Button onclick={() => append('schedule')}>Save schedule</Button>
        <Table caption="Item schedule history" head={['Revision', 'Item', 'Field', 'Old', 'New', 'When']}>
          {#each db.itemScheduleHistory[run.id] ?? [] as change}
            <tr><td>{change.rev}</td><td>{change.item}</td><td>{change.field}</td><td>{change.old ?? 'not set'}</td><td>{change.new ?? 'not set'}</td><td>{change.at}</td></tr>
          {/each}
        </Table>
      {:else}
        <p class="text-sm">Build the first revision before setting a schedule.</p>
      {/if}
    </Box>
    <Box title="Jobs">
      <Table caption="Build jobs" head={['Job', 'Kind', 'Status', 'Warnings or failure']}>
        {#each queue as j (j.id)}
          <tr><td>{j.id}</td><td>{j.kind}</td><td>{j.status}</td><td>{'trace' in j && j.trace ? `Rolled back. ${j.trace}` : j.warnings}</td></tr>
        {/each}
      </Table>
      <p class="text-sm">A failed job is rolled back and you get a notice. There is no retry button: upload or build again.</p>
    </Box>
    <Box title="Revisions (append only)">
      <Table caption="Revisions" head={['Rev', 'When', 'By', 'Note']}>
        {#each revisions as r (r.rev_no)}<tr><td>{r.rev_no}</td><td>{r.at}</td><td>{r.by}</td><td>{r.note}</td></tr>
        {:else}<tr><td colspan="4">No revisions yet. The first build makes revision 1.</td></tr>{/each}
      </Table>
    </Box>
  </Guard>
</Page>
{/if}
{/if}
