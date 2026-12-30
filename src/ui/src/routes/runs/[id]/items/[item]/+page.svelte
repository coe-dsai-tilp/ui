<script lang="ts">
  import { error } from '@sveltejs/kit';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import { active, canSeeRun, canPreviewItems, canWriteProgress, enrolProblem, enrolmentFor, findRun, forum, isEnrolled, markProgress, me, progressState, readable } from '#lib/stub/db.svelte.ts';
  import { runItems } from '#lib/stub/db.svelte.ts';

  const run = $derived(findRun(page.params.id ?? '') ?? error(404, 'No such run'));
  const all = $derived(runItems(run).filter((i) => !i.flags.hidden || canPreviewItems()));
  const at = $derived(all.findIndex((i) => i.item_id === page.params.item));
  const item = $derived(all[at]);
  const access = $derived(item ? readable(run, item) : {ok: false, why: '404 not found'});
  const e = $derived(enrolmentFor(run.id));


  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveItem from '#lib/live/Item.svelte';
</script>

{#if live}
  <LiveItem id={page.params.id ?? ''} item={page.params.item ?? ''} />
{:else}


{#if !canSeeRun(run) || !item}
  <Page title="404 not found"><p>Not found.</p></Page>
{:else if me() && !active()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else}
<Page title={item.title} scenarios="05, 10, 11">
  <p><a class="underline" href="/runs/{run.id}">{run.name}</a> / {item.module}</p>
  {#if !access.ok}
    <Box title="Not available"><p>{access.why}.
      {#if access.why === 'Sign in to read' || (!me() && access.why === 'Enrol to read')}
        <a class="underline" href="/signin?next=/runs/{run.id}/items/{item.item_id}">Sign in</a>
      {:else if !isEnrolled(run.id) && !enrolProblem(run) && access.why === 'Enrol to read'}
        <a class="btn-main" href="/runs/{run.id}/enrol">Enrol</a>
      {/if}
    </p></Box>
  {:else}
    <p class="text-sm">Served as: {access.why}</p>
    {#if item.kind === 'video'}
      <Box title="Video">
        <div class="flex aspect-video items-center justify-center rounded-field bg-ink text-white/70" role="img" aria-label="Video placeholder: {item.title}">video</div>
        <div class="flex gap-2">
          <!-- The accessible name is the visible text (WCAG 2.5.3, audit U22). -->
          <Button>Play or pause</Button>
          <Button>Captions</Button>
        </div>
      </Box>
      <Box title="Transcript"><p>Welcome to the course. In week one we read charts.</p></Box>
    {:else if item.kind === 'quiz'}
      <Box title="Quiz (future)">
        <fieldset disabled class="space-y-1">
          <legend>1. Which chart shows change over time?</legend>
          <label class="block"><input type="radio" name="q1" /> Line chart</label>
          <label class="block"><input type="radio" name="q1" /> Pie chart</label>
        </fieldset>
        <p class="text-sm">Quizzes are out of scope. Only the question bank exists.</p>
      </Box>
    {:else}
      <Box title="Reading">
        <p>A chart has axes, units and a source. Check all three.</p>
        <div class="flex h-40 items-center justify-center rounded-field bg-quiet-soft text-muted" role="img" aria-label="Bar chart: sales rise from 2 to 5 over four quarters">image</div>
        <math display="block" aria-label="mean equals sum over n"><mover><mi>x</mi><mo>¯</mo></mover><mo>=</mo><mfrac><mrow><mo>∑</mo><mi>x</mi></mrow><mi>n</mi></mfrac></math>
      </Box>
    {/if}
    {#if e && canWriteProgress(run, item)}
      <div class="flex gap-2">
        <Button onclick={() => markProgress(run, item, 'in_progress')}>Mark in progress</Button>
        <Button variant="primary" onclick={() => markProgress(run, item, 'done')}>Mark done</Button>
        <span>State: {progressState(e, item.item_id)}</span>
      </div>
    {/if}
    <p><a class="underline" href={forum.problem(run, item.item_id)}>Report a problem with this item (forum service)</a></p>
  {/if}
  <nav aria-label="Items" class="flex justify-between">
    {#if all[at - 1]}<a class="btn-ghost" href="/runs/{run.id}/items/{all[at - 1].item_id}">Previous</a>{:else}<span></span>{/if}
    {#if all[at + 1]}<a class="btn-main" href="/runs/{run.id}/items/{all[at + 1].item_id}">Next</a>{/if}
  </nav>
</Page>

{/if}
{/if}
