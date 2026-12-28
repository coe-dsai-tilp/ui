<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Progress from '#lib/components/Progress.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Table from '#lib/components/Table.svelte';
  import { active, db, me, ui, withdrawEnrolment, canSeeRun } from '#lib/stub/db.svelte.ts';
  import type { EnrolmentNext } from '#lib/api/pending.ts';

  const mine = $derived(db.enrolments.filter((e) => e.user.id === ui.persona));
  const unread = $derived((db.notices[ui.persona] ?? []).filter((n) => !n.read_at));
  const runOf = (e: EnrolmentNext) => db.runs.find((r) => r.id === e.run.id);

  // GET /users/me/enrolments, /users/me/completed-courses, /users/me/certificates, /users/me/withdrawals (api.md 5.7).
  // completed-courses does not repeat certified ones.
  const lists = $derived([
    ['Current', mine.filter((e) => e.status === 'enrolled')],
    ['Completed', mine.filter((e) => e.status === 'completed')],
    ['Certified', mine.filter((e) => e.status === 'certified')],
    ['Withdrawn', mine.filter((e) => e.status === 'withdrawn' || e.status === 'removed')]
  ] as const);

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveMyLearning from '#lib/live/MyLearning.svelte';
</script>

{#if live}
  <LiveMyLearning />
{:else}

{#if !me()}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/me">Sign in</a> to view learning.</p></Page>
{:else if !active()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account. <a class="underline" href="/me/notices">Read your notices</a>.</p></Page>
{:else}
<Page title="My learning" scenarios="05, 13">
  <p>Welcome, {me()?.display_name}.</p>
  {#if unread.length}
    <Box title="Needs your attention">
      <ul class="list-disc pl-5">{#each unread as n (n.id)}<li>{n.kind}: {n.text}</li>{/each}</ul>
      <a class="btn-ghost" href="/me/notices">All notices</a>
    </Box>
  {/if}
  {#each lists as [title, list] (title)}
    <Box title="{title} ({list.length})">
      {#if list.length}
        <Table caption="{title} enrolments" head={['Course', 'Run', 'Progress', 'Action']}>
          {#each list as e (e.id)}
            <tr>
              <td>{runOf(e) && canSeeRun(runOf(e)!) ? runOf(e)?.course.title : 'Unavailable run'}</td>
              <td>{#if runOf(e) && canSeeRun(runOf(e)!)}<a class="underline" href="/me/enrolments/{e.id}">{e.run.name}</a>{:else}Not available{/if}</td>
              <td>{e.progress_summary.done} of {e.progress_summary.total} done<Progress done={e.progress_summary.done} total={e.progress_summary.total} /></td>
              <td>
                {#if e.status === 'enrolled' && runOf(e) && canSeeRun(runOf(e)!)}
                  <div class="flex gap-2"><a class="btn-main" href="/runs/{e.run.id}">Continue</a><Button onclick={() => withdrawEnrolment(e)}>Withdraw</Button></div>
                {:else if runOf(e) && canSeeRun(runOf(e)!)}<a class="btn-main" href="/runs/{e.run.id}">Open run</a>{/if}
              </td>
            </tr>
          {/each}
        </Table>
      {:else if title === 'Current'}
        <p>No current runs. <a class="btn-main" href="/">Browse the catalogue</a></p>
      {:else}
        <p class="text-sm">None.</p>
      {/if}
    </Box>
  {/each}
</Page>

{/if}
{/if}
