<script lang="ts">
  // GET /runs/{run} and GET /runs/{run}/items (api.md 5.4, 5.6, flow 3).
  // The API decides what may be read; each item carries its own decision.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import { ApiError, all, get, message, latestRead } from '#lib/api/client.ts';
  import { activeUser, mayManage, onboarded, session } from '#lib/api/session.svelte.ts';
  import type { EnrolmentNext as Enrolment } from '#lib/api/pending.ts';
  import type { OutlineItem, Run } from '#lib/api/schema.ts';
  import { FORUM_UI, forumLinks } from '#lib/api/forum.ts';

  let { id }: { id: string } = $props();
  let run: Run | null = $state(null);
  let items: OutlineItem[] = $state([]);
  let mine: Enrolment | undefined = $state();
  let loading = $state(true);
  let error = $state('');
  let missing = $state(false);

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const key = encodeURIComponent(id);
    const who = session.me?.id;
    loading = true;
    error = '';
    missing = false;
    Promise.all([
      get<Run>(`/runs/${key}`),
      all<OutlineItem>(`/runs/${key}/items`),
      who ? all<Enrolment>('/users/me/enrolments') : Promise.resolve([] as Enrolment[])
    ])
      .then(([r, list, enrolments]) => {
        if (!current()) return;
        run = r;
        items = list;
        mine = enrolments.find((e) => e.run.id === r.id && (e.status === 'enrolled' || e.status === 'completed' || e.status === 'certified'));
      })
      .catch((e) => {
        if (!current()) return;
        if (e instanceof ApiError && e.status === 404) missing = true;
        else error = message(e);
      })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  const why = (i: OutlineItem) => {
    // The API sends a short reason, such as "enrolment-required".
    const read = i.read as unknown as { allowed: boolean; via: string; reason?: string | null; available_from?: string };
    if (read.allowed) return `open, ${read.via}`;
    const reason = String(read.reason ?? 'not open');
    if (reason === 'not-yet-available') return `opens ${read.available_from ?? 'later'}`;
    return reason.split('/').pop()!.replaceAll('-', ' ');
  };
</script>

{#if loading}
  <Page title="Run"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if error || !run}
  <Page title="Run"><p role="alert">{error}</p></Page>
{:else}
  <Page title="{run.course.title}: {run.name}" scenarios="01, 10, 11, 12, 13">
    <Box title="About this run">
      <dl class="grid grid-cols-[max-content_1fr] gap-x-4 text-sm">
        <dt>Status</dt><dd>{run.status}</dd>
        <dt>Starts</dt><dd>{run.starts_at ?? 'not set'}</dd>
        <dt>Ends</dt><dd>{run.ends_at ?? 'self-paced'}</dd>
        <dt>Enrolment</dt><dd>{run.enrol_opens_at ?? 'not set'} to {run.enrol_closes_at ?? 'not set'}</dd>
        <dt>Capacity</dt><dd>{run.capacity ?? 'no limit'}</dd>
        <dt>Language</dt><dd>{String(run.meta?.language ?? 'en')}</dd>
        <dt>Access</dt><dd>{run.access_mode}{run.access_audience ? `, ${run.access_audience}` : ''}</dd>
      </dl>
      {#if mine}
        <p>You are {mine.status}. <a class="btn-main" href="/me/enrolments/{mine.id}">See progress</a></p>
      {:else if !session.me}
        <p><a class="btn-main" href="/signin?next=/runs/{run.id}/enrol">Sign in to enrol</a></p>
      {:else if !activeUser()}
        <p>Learning is unavailable for this account.</p>
      {:else if !onboarded()}
        <p><a class="btn-main" href="/onboarding">Finish on-boarding</a> before you enrol.</p>
      {:else if ['scheduled', 'enrolling', 'running'].includes(run.status)}
        <p><a class="btn-main" href="/runs/{run.id}/enrol">Enrol in this run</a></p>
      {:else}
        <p>This run is not taking enrolments ({run.status}).</p>
      {/if}
      {#if FORUM_UI}<p><a class="btn-ghost" href={forumLinks.discussion(run)}>Discussion</a></p>{/if}
      {#if mayManage(run)}<p><a class="btn-main" href="/staff/runs/{run.id}">Manage this run</a></p>{/if}
    </Box>
    <Box title="Items">
      {#if items.length}
        <ul class="space-y-1">
          {#each items as i (i.item_id)}
            <li><a class="underline" href="/runs/{run.id}/items/{i.item_id}">{i.title || i.item_id}</a> <span class="text-sm text-muted">({i.kind || 'item'}; {why(i)})</span></li>
          {/each}
        </ul>
        <p class="text-sm">Item titles come from the revision manifest, which no worker builds yet, so the item id is shown.</p>
      {:else}
        <p>No items yet.</p>
      {/if}
    </Box>
  </Page>
{/if}
