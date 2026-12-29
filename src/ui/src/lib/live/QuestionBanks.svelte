<script lang="ts">
  // The question bank of a course (api.md 5.10), read only:
  // GET /courses/{course}/question-bank/versions, newest first, and
  // GET /courses/{course}/question-bank/versions/{n} for its questions.
  // qb.write on the course is needed; the API checks it. A new version needs
  // an upload to S3 and the qb.build worker, which are not connected here.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, all, get, latestRead, message } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { QuestionBankVersion, QuestionBankVersionSummary } from '#lib/api/schema.ts';

  let course = $state('');
  let applied = $state('');
  let versions: QuestionBankVersionSummary[] = $state([]);
  let detail: QuestionBankVersion | null = $state(null);
  let loading = $state(false);
  let error = $state('');
  let detailError = $state('');
  // Each Show press reads again, even for the same course, so a failed read can be retried.
  let asks = $state(0);

  const reads = latestRead();
  $effect(() => {
    const current = reads.start();
    const c = applied;
    void asks;
    detail = null;
    detailError = '';
    shows++;
    if (!session.me?.id || !c) return;
    loading = true;
    all<QuestionBankVersionSummary>(`/courses/${encodeURIComponent(c)}/question-bank/versions`)
      .then((list) => {
        if (!current()) return;
        versions = list;
        error = '';
      })
      .catch((e) => {
        if (!current()) return;
        versions = [];
        error = e instanceof ApiError && e.status === 403 ? 'You cannot read this question bank: qb.write on the course is needed.' : e instanceof ApiError && e.status === 404 ? 'No such course.' : message(e);
      })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });

  // Only the last version clicked, for the course still shown, is used.
  let shows = 0;
  async function show(v: QuestionBankVersionSummary) {
    const n = ++shows;
    const c = applied;
    detailError = '';
    try {
      const got = await get<QuestionBankVersion>(`/courses/${encodeURIComponent(c)}/question-bank/versions/${v.version_no}`);
      if (n === shows && applied === c) detail = got;
    } catch (e) {
      // Shown under the list, which stays, so another version can still be picked.
      if (n === shows && applied === c) { detail = null; detailError = `Version ${v.version_no}: ${message(e)}`; }
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/question-banks">Sign in</a> to see question banks.</p></Page>
{:else}
  <Page title="Question bank" scenarios="05, 14">
    <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); applied = course.trim(); asks++; }}>
      <Input label="Course slug" bind:value={course} placeholder="intro-signals" />
      <Button type="submit">Show</Button>
    </form>
    {#if !applied}
      <p>Enter a course slug to see its question bank.</p>
    {:else if loading}
      <p>Loading...</p>
    {:else if error}
      <p role="alert">{error}</p>
    {:else}
      <Table caption="Question bank versions of {applied}, newest first" head={['Version', 'Note', 'Created', 'Questions']}>
        {#each versions as v (v.id)}
          <tr><td>{v.version_no}</td><td>{v.note ?? '-'}</td><td>{v.created_at}</td><td><Button onclick={() => show(v)}>Show</Button></td></tr>
        {:else}
          <tr><td colspan="4">No version yet.</td></tr>
        {/each}
      </Table>
      {#if detailError}<p class="text-sm" role="alert">{detailError}</p>{/if}
      {#if detail}
        <Box title="Version {detail.version_no}: {detail.question_ids.length} questions">
          <ul class="list-disc pl-5 text-sm">{#each detail.question_ids as q, i (i)}<li>{q.id}{q.tags?.length ? ` (${q.tags.join(', ')})` : ''}</li>{/each}</ul>
          <p class="text-sm">Answer keys stay on the server.</p>
        </Box>
      {/if}
    {/if}
    <p class="text-sm">A new version needs a question archive uploaded to S3 and built by the qb.build worker. Neither is connected yet, so this page is read only.</p>
  </Page>
{/if}
