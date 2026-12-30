<script lang="ts">
  import { onDestroy } from 'svelte';
  let mounted = true;
  onDestroy(() => { mounted = false; });
  // POST /runs/{run}/enrolments, no body (api.md 5.7, flow 4). The API checks
  // the window, capacity, on-boarding and any active enrolment, and answers
  // with a problem when one fails; the problem's text is shown as it comes.
  // The API has no per-run notice, so only the Run's own fields are shown.
  import { goto } from '$app/navigation';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import { ApiError, authSnapshot, currentAuth, get, latestRead, message, post } from '#lib/api/client.ts';
  import { activeUser, onboarded, session } from '#lib/api/session.svelte.ts';
  import { say } from '#lib/stub/db.svelte.ts';
  import type { Enrolment, Run } from '#lib/api/schema.ts';

  let { id }: { id: string } = $props();
  let run: Run | null = $state(null);
  let loading = $state(true);
  let error = $state('');
  let missing = $state(false);
  let busy = $state(false);

  const reads = latestRead();
  $effect(() => {
    session.me?.id;
    const current = reads.start();
    loading = true;
    error = '';
    missing = false;
    get<Run>(`/runs/${encodeURIComponent(id)}`)
      .then((r) => { if (current()) run = r; })
      .catch((e) => {
        if (!current()) return;
        if (e instanceof ApiError && e.status === 404) missing = true;
        else error = message(e);
      })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  async function accept() {
    if (!run || busy || !activeUser() || !onboarded()) return;
    const auth = authSnapshot();
    const target = run.id;
    const name = run.name;
    const route = id;
    const stillHere = () => mounted && currentAuth(auth) && id === route && run?.id === target;
    busy = true;
    try {
      const e = await post<Enrolment>(`/runs/${encodeURIComponent(run.id)}/enrolments`);
      if (!stillHere()) return;
      say(`Enrolled in ${run.name}.`);
      await goto(`/me/enrolments/${e.id}`);
    } catch (e) {
      if (!stillHere()) {
        // Moved to another page meanwhile: still say that it failed, and for which run.
        if (currentAuth(auth)) say(`Enrolling in ${name} failed: ${message(e)}`);
        return;
      }
      const enrolment = e instanceof ApiError ? (e.problem.enrolment as { id?: string } | undefined) : undefined;
      say(message(e));
      if (enrolment?.id) await goto(`/me/enrolments/${enrolment.id}`);
    } finally {
      busy = false;
    }
  }
</script>

{#if loading}
  <Page title="Enrol"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if error || !run}
  <Page title="Enrol"><p role="alert">{error}</p></Page>
{:else}
  <Page title="Enrol: {run.name}" scenarios="01, 03, 13">
    {#if !session.me}
      <p><a class="btn-main" href="/signin?next=/runs/{run.id}/enrol">Sign in to enrol</a></p>
    {:else if !activeUser()}
      <p>Learning is unavailable for this account.</p>
    {:else if !onboarded()}
      <p>Finish on-boarding before you enrol. <a class="btn-main" href="/onboarding?next=/runs/{run.id}/enrol">Complete on-boarding</a></p>
    {:else}
      <Box title="You are enrolling in">
        <dl class="grid grid-cols-[max-content_1fr] gap-x-4 text-sm">
          <dt>Course</dt><dd>{run.course.title}</dd>
          <dt>Run</dt><dd>{run.name} ({run.short})</dd>
          <dt>Status</dt><dd>{run.status}</dd>
          <dt>Runs</dt><dd>{run.starts_at ?? 'not set'} to {run.ends_at ?? 'self-paced'}</dd>
          <dt>Enrolment</dt><dd>{run.enrol_opens_at ?? 'not set'} to {run.enrol_closes_at ?? 'not set'}</dd>
        </dl>
        <p class="text-sm">The API checks the enrolment window, the seats and your on-boarding, and says why if it refuses.</p>
      </Box>
      {#if session.me.is_minor}<p>You are under 18. Messages to your guardian are not built in the API yet.</p>{/if}
      <div class="flex flex-wrap items-center gap-3">
        <Button variant="primary" onclick={accept} disabled={busy}>Enrol</Button>
        <a class="btn-ghost" href="/runs/{run.id}">Back to the run</a>
      </div>
    {/if}
  </Page>
{/if}
