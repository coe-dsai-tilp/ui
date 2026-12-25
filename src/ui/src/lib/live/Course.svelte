<script lang="ts">
  // GET /courses/{course} and GET /courses/{course}/runs, current and archive (api.md 5.3).
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import { ApiError, all, get, message, latestRead } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Course, RunSummary } from '#lib/api/schema.ts';

  let { slug }: { slug: string } = $props();
  let course: Course | null = $state(null);
  let current: RunSummary[] = $state([]);
  let archive: RunSummary[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let missing = $state(false);

  const reads = latestRead();
  $effect(() => {
    session.me?.id;
    const valid = reads.start();
    const key = encodeURIComponent(slug);
    loading = true;
    error = '';
    missing = false;
    Promise.all([
      get<Course>(`/courses/${key}`),
      all<RunSummary>(`/courses/${key}/runs`),
      all<RunSummary>(`/courses/${key}/runs?archive=true`)
    ])
      .then(([c, now, every]) => {
        if (!valid()) return;
        course = c;
        current = now;
        archive = every.filter((r) => r.status === 'closed' || r.status === 'archived');
      })
      .catch((e) => {
        if (!valid()) return;
        if (e instanceof ApiError && e.status === 404) missing = true;
        else error = message(e);
      })
      .finally(() => { if (valid()) loading = false; });
    return () => reads.invalidate();
  });

  const groups = $derived([
    ['Current runs', current],
    ['Archive', archive]
  ] as const);
</script>

{#if loading}
  <Page title="Course"><p>Loading...</p></Page>
{:else if missing}
  <Page title="404 not found"><p>No such course.</p></Page>
{:else if error || !course}
  <Page title="Course"><p role="alert">{error}</p></Page>
{:else}
  <Page title={course.title} scenarios="01, 11, 14">
    <p>{course.summary} Floated by {course.org.name}.</p>
    {#each groups as [title, list] (title)}
      <Box {title}>
        <ul class="list-disc pl-5">
          {#each list as r (r.id)}
            <li><a class="underline" href="/runs/{r.id}">{r.name}</a> ({r.status}, {r.access_mode})</li>
          {:else}
            <li>None.</li>
          {/each}
        </ul>
      </Box>
    {/each}
  </Page>
{/if}
