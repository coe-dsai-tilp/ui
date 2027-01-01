<script lang="ts">
  import { away } from '#lib/live/away.svelte.ts';
  // A save, Create run or Create course can end after the person left: see away().
  const leave = away();
  // Courses of an org (api.md 5.3):
  // - GET /orgs, then GET /orgs/{id}/courses (staff with course.update also see
  //   courses with no current run);
  // - POST /orgs/{id}/courses {slug, title, summary} needs course.create on the org;
  // - GET /courses/{course} for its ETag, then PATCH /courses/{course} (merge
  //   patch, If-Match) needs course.update;
  // - POST /courses/{course}/runs {name} makes a draft run; it needs run.create.
  // The API checks every permission and validates every field.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Select from '#lib/components/Select.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, all, authSnapshot, fieldErrors, latestRead, message, post, request } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Course, Org, Run } from '#lib/api/schema.ts';

  let orgs: Org[] = $state([]);
  let orgName = $state('');
  const org = $derived(orgs.find((o) => o.name === orgName));
  let courses: Course[] = $state([]);
  let loading = $state(true);
  let error = $state('');

  // New course.
  let slug = $state('');
  let title = $state('');
  let summary = $state('');
  let errors: Record<string, string> = $state({});
  let note = $state('');
  // A save, Create run or Create course is out. Edit, New run, Cancel and the
  // organisation wait for it, so its answer, or its failure, is always shown.
  let busy = $state(false);

  // Editing one course, or adding a run to it.
  let open = $state('');
  let mode: 'edit' | 'run' = $state('edit');
  let editTitle = $state('');
  let editSummary = $state('');
  // The ETag of the course as the edit form showed it. Saving sends this one, so
  // a change made by someone else after the form opened gives 412, not an undo.
  let editEtag: string | null = $state(null);
  let opening = $state(false);
  // Each Edit or New run click gets a number, so a late answer for an earlier
  // row can neither fill nor flag the row open now.
  let turn = 0;
  let runName = $state('');
  let rowErrors: Record<string, string> = $state({});
  let made: Run | null = $state(null);

  // A save, Create run or Create course that fails after the page was left: the
  // next page says what failed, unless someone else has signed in meanwhile.
  const left = (here: () => boolean, auth: ReturnType<typeof authSnapshot>, what: string, e: unknown) => {
    if (here()) return false;
    leave.tell(`${what} failed: ${message(e)}`, auth);
    return true;
  };

  $effect(() => {
    if (!session.me?.id) return;
    all<Org>('/orgs')
      .then((list) => {
        orgs = list;
        if (!list.some((o) => o.name === orgName)) orgName = list[0]?.name ?? '';
      })
      .catch((e) => { error = message(e); loading = false; });
  });

  const reads = latestRead();
  async function refresh() {
    if (!org) return;
    const current = reads.start();
    loading = true;
    try {
      const list = await all<Course>(`/orgs/${encodeURIComponent(org.id)}/courses`);
      if (!current()) return;
      courses = list;
      error = '';
    } catch (e) {
      if (current()) error = message(e);
    } finally {
      if (current()) loading = false;
    }
  }
  $effect(() => {
    void org?.id;
    refresh();
    return () => reads.invalidate();
  });

  async function create() {
    if (!org) return;
    // The org this course is made in. If another org is picked before the answer
    // comes, the answer is not shown in that org's box.
    const into = org.id;
    const same = () => org?.id === into;
    const auth = authSnapshot();
    const here = leave.at();
    errors = {};
    note = '';
    busy = true;
    const sent = { slug: slug.trim(), title: title.trim(), summary: summary.trim() };
    try {
      const c = await post<Course>(`/orgs/${encodeURIComponent(into)}/courses`, sent);
      if (!same()) return;
      note = `Created ${c.title}. It stays out of the public catalogue until it has a current run.`;
      // Clear the form only if nothing was typed into it while the call ran.
      if (slug.trim() === sent.slug && title.trim() === sent.title && summary.trim() === sent.summary) slug = title = summary = '';
      await refresh();
    } catch (e) {
      if (left(here, auth, `Creating the course "${sent.title || sent.slug}"`, e) || !same()) return;
      const f = fieldErrors(e);
      errors = Object.keys(f).length ? f : { form: message(e) };
    } finally {
      busy = false;
    }
  }

  async function start(c: Course, m: 'edit' | 'run') {
    const mine = ++turn;
    open = c.id;
    mode = m;
    rowErrors = {};
    made = null;
    editTitle = c.title;
    editSummary = c.summary ?? '';
    editEtag = null;
    runName = '';
    opening = false;
    if (m !== 'edit') return;
    // Read the course now, so the form shows the current version and keeps its
    // ETag. The fields stay disabled until then, so nothing typed is based on
    // an old version.
    opening = true;
    try {
      const cur = await request<Course>('GET', `/courses/${encodeURIComponent(c.slug)}`);
      if (mine !== turn) return;
      editTitle = cur.data.title;
      editSummary = cur.data.summary ?? '';
      editEtag = cur.etag;
      courses = courses.map((x) => (x.id === c.id ? { ...x, ...cur.data } : x));
    } catch (e) {
      if (mine === turn) rowErrors = { form: message(e) };
    } finally {
      if (mine === turn) opening = false;
    }
  }

  async function saveCourse(c: Course) {
    const mine = turn;
    const auth = authSnapshot();
    const here = leave.at();
    rowErrors = {};
    busy = true;
    try {
      if (!editEtag) {
        rowErrors = { form: 'The course is still loading. Try again in a moment.' };
        return;
      }
      const reply = await request<Course>('PATCH', `/courses/${encodeURIComponent(c.slug)}`, { body: { title: editTitle.trim(), summary: editSummary.trim() }, ifMatch: editEtag, mergePatch: true });
      courses = courses.map((x) => (x.id === c.id ? { ...x, ...reply.data } : x));
      // Close the form only if it is still this course's: another row may be open now.
      // The fields are disabled while saving, so nothing typed is lost.
      if (mine === turn) open = '';
    } catch (e) {
      if (left(here, auth, `Saving the course "${c.title}"`, e)) return;
      // An answer for a row that is no longer open is not shown under another.
      if (mine !== turn) return;
      if (e instanceof ApiError && e.status === 412) {
        rowErrors = { form: 'Someone changed this course after you opened it. Open Edit again to see the current version, then save.' };
      } else {
        const f = fieldErrors(e);
        rowErrors = Object.keys(f).length ? f : { form: message(e) };
      }
    } finally {
      busy = false;
    }
  }

  async function addRun(c: Course) {
    const mine = turn;
    rowErrors = {};
    made = null;
    if (!runName.trim()) {
      rowErrors = { name: 'A name is required.' };
      return;
    }
    const auth = authSnapshot();
    const here = leave.at();
    const sentName = runName.trim();
    busy = true;
    try {
      const reply = await post<Run>(`/courses/${encodeURIComponent(c.slug)}/runs`, { name: sentName });
      // The new run shows under the course it was made for, if that row is still open.
      if (mine === turn) made = reply;
      if (mine === turn && runName.trim() === sentName) runName = '';
    } catch (e) {
      if (left(here, auth, `Creating the run "${sentName}" in ${c.title}`, e)) return;
      if (mine !== turn) return;
      const f = fieldErrors(e);
      rowErrors = Object.keys(f).length ? f : { form: message(e) };
    } finally {
      busy = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/courses">Sign in</a> to manage courses.</p></Page>
{:else}
  <Page title="Courses" scenarios="04, 14">
    <Select label="Organisation" options={orgs.map((o) => o.name)} bind:value={orgName} disabled={busy} />
    {#if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      <Table caption="Courses of {orgName}" head={['Course', 'Code', 'Current runs', 'Actions']}>
        {#each courses as c (c.id)}
          <tr>
            <td><a class="underline" href="/courses/{c.slug}">{c.title}</a></td><td>{c.code}</td>
            <td>{c.current_runs.length || 'None. Hidden from the public catalogue.'}</td>
            <td><div class="flex flex-wrap gap-2"><Button onclick={() => start(c, 'edit')} disabled={busy}>Edit</Button><Button onclick={() => start(c, 'run')} disabled={busy}>New run</Button></div></td>
          </tr>
          {#if open === c.id}
            <tr><td colspan="4">
              {#if mode === 'edit'}
                <Input label="Title" bind:value={editTitle} error={rowErrors.title} disabled={opening || busy} />
                <Input label="Summary" bind:value={editSummary} error={rowErrors.summary} disabled={opening || busy} />
                {#if opening}<p class="text-sm" role="status">Loading the current version of the course...</p>{/if}
                <div class="flex gap-2"><Button onclick={() => saveCourse(c)} disabled={busy || opening}>Save</Button><Button onclick={() => { open = ''; turn++; }} disabled={busy}>Cancel</Button></div>
              {:else}
                <Input label="Run name" bind:value={runName} error={rowErrors.name} />
                <p class="text-sm">The run starts as a draft and closed. Set its dates and access on its page, then submit it for approval.</p>
                <div class="flex gap-2"><Button onclick={() => addRun(c)} disabled={busy}>Create run</Button><Button onclick={() => { open = ''; turn++; }} disabled={busy}>Cancel</Button></div>
                {#if made}<p class="text-sm" role="status">Created draft run {made.short}. <a class="underline" href="/staff/runs/{made.id}">Open it</a></p>{/if}
              {/if}
              {#if rowErrors.form}<p class="text-sm" role="alert">{rowErrors.form}</p>{/if}
            </td></tr>
          {/if}
        {:else}
          <tr><td colspan="4">No courses you can see in this organisation.</td></tr>
        {/each}
      </Table>
      <Box title="New course in {orgName}">
        <Input label="Slug" bind:value={slug} error={errors.slug} />
        <Input label="Title" bind:value={title} error={errors.title} />
        <Input label="Summary" bind:value={summary} error={errors.summary} />
        <Button variant="primary" onclick={create} disabled={busy}>Create course</Button>
        {#if errors.form}<p class="text-sm" role="alert">{errors.form}</p>{/if}
        {#if note}<p class="text-sm" role="status">{note}</p>{/if}
      </Box>
    {/if}
  </Page>
{/if}
