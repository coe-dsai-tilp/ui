<script lang="ts">
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import { active, canSeeRun, completeEnrolment, db, findRun, me, progressState, say, ui } from '#lib/stub/db.svelte.ts';
  import { runItems } from '#lib/stub/db.svelte.ts';

  // GET /enrolments/{id} is for the owner only.
  const e = $derived(db.enrolments.find((x) => x.id === page.params.id && x.user.id === ui.persona));
  const run = $derived(e && findRun(e.run.id));
  const list = $derived(run ? runItems(run).filter((i) => !i.flags.hidden) : []);
  const done = $derived(list.filter((i) => e && progressState(e, i.item_id) === 'done').length);
  let markAll = $state(false);

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveEnrolment from '#lib/live/Enrolment.svelte';
</script>

{#if live}
  <LiveEnrolment id={page.params.id ?? ''} />
{:else}

{#if !me()}
  <Page title="401 unauthenticated"><p>Sign in to view progress.</p></Page>
{:else if !active()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else if !e || !run || !canSeeRun(run)}
  <Page title="404 not found"><p>No such enrolment for this persona.</p></Page>
{:else}
<Page title="Progress: {run.name}" scenarios="05, 06">
  <p>Status <strong>{e.status}</strong>. {done} of {list.length} items done. <a class="btn-main" href="/runs/{run.id}">Open the run</a></p>
  <progress max={list.length} value={done} aria-label="Items done"></progress>
  <Box title="Items">
    <ul class="list-disc pl-5">
      {#each list as i (i.item_id)}
        <li><a class="underline" href="/runs/{run.id}/items/{i.item_id}">{i.title}</a>: {progressState(e, i.item_id)}</li>
      {/each}
    </ul>
    <p class="text-sm">The run is completed for you when every item is done.</p>
  </Box>
  {#if e.status === 'enrolled'}
    <Box title="Mark this run complete">
      <p class="text-sm">You can mark it complete even with items unfinished.</p>
      {#if done < list.length}<Check label="Also mark the {list.length - done} unfinished items done" bind:checked={markAll} />{/if}
      <Button variant="primary" onclick={() => completeEnrolment(e, markAll)}>Mark complete</Button>
    </Box>
  {/if}
  <Box title="Certificate">
    {#if e.status === 'certified'}
      <p>Issued. <Button onclick={() => say('A signed, short-lived download link would open here.')}>Download PDF</Button></p>
    {:else}
      <p>Not issued. Certificates need quizzes and certificate rules, which are future work.</p>
    {/if}
  </Box>
</Page>
{/if}
{/if}
