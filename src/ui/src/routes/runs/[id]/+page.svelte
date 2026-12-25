<script lang="ts">
  import { error } from '@sveltejs/kit';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import { active, canSeeRun, canPreviewItems, enrolmentFor, enrolProblem, findRun, forum, isEnrolled, isStaff, me, readable } from '#lib/stub/db.svelte.ts';
  import { runItems } from '#lib/stub/db.svelte.ts';

  const run = $derived(findRun(page.params.id ?? '') ?? error(404, 'No such run'));
  const visible = $derived(canSeeRun(run));
  const all = $derived(runItems(run).filter((i) => !i.flags.hidden || canPreviewItems()));
  const modules = $derived([...new Set(all.map((i) => i.module))]);
  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveRun from '#lib/live/Run.svelte';
</script>

{#if live}
  <LiveRun id={page.params.id ?? ''} />
{:else}

{#if !visible}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if me() && !active()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else}
<Page title="{run.course.title}: {run.name}" scenarios="01, 10, 11, 12, 13">
    <Box title="About this run">
      <dl class="grid grid-cols-[max-content_1fr] gap-x-4 text-sm">
        <dt>Status</dt><dd>{run.status}</dd>
        <dt>Starts</dt><dd>{run.starts_at ?? 'not set'}</dd>
        <dt>Ends</dt><dd>{run.ends_at ?? 'self-paced'}</dd>
        <dt>Enrolment</dt><dd>{run.enrol_opens_at} to {run.enrol_closes_at}</dd>
        <dt>Language</dt><dd>{String(run.meta?.language ?? 'en')}</dd>
        <dt>Certificate</dt><dd>None issued yet. Certificates need quizzes, which are future work.</dd>
        <dt>Access</dt><dd>{run.access_mode}{run.access_audience ? `, ${run.access_audience}` : ''}</dd>
      </dl>
      {#if isEnrolled(run.id)}
        <p>You are enrolled. <a class="underline" href="/me/enrolments/{enrolmentFor(run.id)?.id}">See progress</a></p>
      {:else if !me()}
        <p><a class="underline" href="/signin?next=/runs/{run.id}/enrol">Sign in to enrol</a></p>
      {:else if !enrolProblem(run)}
        <p><a class="underline" href="/runs/{run.id}/enrol">Enrol in this run</a></p>
      {:else}
        <p>{enrolProblem(run)}</p>
      {/if}
      <p>
        <a class="underline" href={forum.discussion(run)}>Discussion (forum service)</a>
        {#if isStaff()} | <a class="underline" href="/staff/runs/{run.id}">Manage this run</a>{/if}
      </p>
    </Box>
    {#each modules as m (m)}
      <Box title={m}>
        <ul class="space-y-1">
          {#each all.filter((i) => i.module === m) as i (i.item_id)}
            {@const r = readable(run, i)}
            <li>
              {#if r.ok}<a class="underline" href="/runs/{run.id}/items/{i.item_id}">{i.title}</a>{:else}<span>{i.title}</span>{/if}
              <span class="text-sm text-gray-600">({i.kind}; {r.why})</span>
            </li>
          {/each}
        </ul>
      </Box>
    {/each}
    <p class="text-sm">Found a problem in an item? Open it and use "Report a problem".</p>
</Page>
{/if}
{/if}
