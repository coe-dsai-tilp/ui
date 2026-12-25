<script lang="ts">
  // GET /users/me/enrolments, /users/me/completed-courses and /users/me/withdrawals;
  // POST /enrolments/{id}/withdraw (api.md 5.7).
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Table from '#lib/components/Table.svelte';
  import { all, message, post } from '#lib/api/client.ts';
  import { activeUser, session } from '#lib/api/session.svelte.ts';
  import { say } from '#lib/stub/db.svelte.ts';
  import type { Enrolment } from '#lib/api/schema.ts';

  let enrolments: Enrolment[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let busy = $state('');

  async function refresh() {
    try {
      const lists = await Promise.all([
        all<Enrolment>('/users/me/enrolments'),
        all<Enrolment>('/users/me/completed-courses'),
        all<Enrolment>('/users/me/withdrawals')
      ]);
      const byId = new Map<string, Enrolment>();
      for (const e of lists.flat()) byId.set(e.id, e);
      enrolments = [...byId.values()];
      error = '';
    } catch (e) {
      error = message(e);
    } finally {
      loading = false;
    }
  }

  $effect(() => {
    if (session.me) refresh();
  });

  async function withdraw(e: Enrolment) {
    if (busy) return;
    busy = e.id;
    try {
      await post(`/enrolments/${e.id}/withdraw`);
      say(`Withdrawn from ${e.run.name}.`);
      await refresh();
    } catch (err) {
      say(message(err));
    } finally {
      busy = '';
    }
  }

  const status = (e: Enrolment) => e.status as string;
  const lists = $derived([
    ['Current', enrolments.filter((e) => status(e) === 'enrolled')],
    ['Completed', enrolments.filter((e) => status(e) === 'completed')],
    ['Certified', enrolments.filter((e) => status(e) === 'certified')],
    ['Withdrawn', enrolments.filter((e) => status(e) === 'withdrawn' || status(e) === 'removed')]
  ] as const);
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/me">Sign in</a> to view learning.</p></Page>
{:else if !activeUser()}
  <Page title="403 user-suspended"><p>Learning is unavailable for this account.</p></Page>
{:else}
  <Page title="My learning" scenarios="05, 13">
    <p>Welcome, {session.me.display_name ?? session.me.email}.</p>
    {#if !session.me.onboarding.finished}
      <p><a class="underline" href="/onboarding">Finish on-boarding</a> to enrol in a run.</p>
    {/if}
    {#if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      {#each lists as [title, list] (title)}
        <Box title="{title} ({list.length})">
          {#if list.length}
            <Table caption="{title} enrolments" head={['Run', 'Code', 'Progress', 'Action']}>
              {#each list as e (e.id)}
                <tr>
                  <td><a class="underline" href="/me/enrolments/{e.id}">{e.run.name}</a></td>
                  <td>{e.run.short}</td>
                  <td>{e.progress_summary.done} of {e.progress_summary.total} done</td>
                  <td>
                    <div class="flex gap-2">
                      <a class="underline" href="/runs/{e.run.id}">Open run</a>
                      {#if status(e) === 'enrolled' || status(e) === 'completed'}
                        <Button onclick={() => withdraw(e)} disabled={busy === e.id}>Withdraw</Button>
                      {/if}
                    </div>
                  </td>
                </tr>
              {/each}
            </Table>
          {:else if title === 'Current'}
            <p>No current runs. <a class="underline" href="/">Browse the catalogue</a></p>
          {:else}
            <p class="text-sm">None.</p>
          {/if}
        </Box>
      {/each}
    {/if}
  </Page>
{/if}
