<script lang="ts">
  import { error } from '@sveltejs/kit';
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Select from '#lib/components/Select.svelte';
  import { active, canSeeRun, enrol, enrolProblem, findRun, hidden, isEnrolled, me, say } from '#lib/stub/db.svelte.ts';
  import { notice } from './stub.ts';

  const run = $derived(findRun(page.params.id ?? '') ?? error(404, 'No such run'));
  let language = $state('English');

  async function accept() {
    if (enrol(run)) await goto(`/runs/${run.id}`);
  }
  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveEnrol from '#lib/live/Enrol.svelte';
</script>

{#if live}
  <LiveEnrol id={page.params.id ?? ''} />
{:else}

{#if !canSeeRun(run) || hidden(run)}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if me() && !active()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else}
<Page title="Enrol: {run.name}" scenarios="01, 03, 13">
  {#if !me()}
    <p><a class="btn-main" href="/signin?next=/runs/{run.id}/enrol">Sign in to enrol</a></p>
  {:else if isEnrolled(run.id)}
    <p>Already enrolled. <a class="btn-main" href="/runs/{run.id}">Open the run</a></p>
  {:else if enrolProblem(run)}
    <p>{enrolProblem(run)}</p>
    {#if !me()?.onboarding.finished}<a class="btn-main" href="/onboarding">Complete onboarding</a>{/if}
  {:else}
    <Select label="Notice language" options={['English', 'Hindi']} bind:value={language} />
    <Box title="What this run collects">
      <p>{notice.text[language as 'English' | 'Hindi']}</p>
      <p class="text-sm break-all">Version {notice.notice_version}<br />SHA-256 {notice.notice_sha256}</p>
    </Box>
    {#if me()?.is_minor}<p>You are under 18. The real system tells your guardian by email when you enrol. This prototype sends no email.</p>{/if}
    <div class="flex gap-2">
      <Button variant="primary" onclick={accept}>Accept and enrol</Button>
      <Button onclick={() => say('Declined. Only the decline is recorded. No enrolment.')}>Decline</Button>
    </div>
    <p><a class="btn-ghost" href="/courses/{run.course.short}">Other runs of this course</a></p>
  {/if}
</Page>

{/if}
{/if}
