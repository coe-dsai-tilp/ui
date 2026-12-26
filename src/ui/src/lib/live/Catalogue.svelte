<script lang="ts">
  // GET /courses (api.md 5.3), public.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Input from '#lib/components/Input.svelte';
  import { all, message, latestRead } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Course } from '#lib/api/schema.ts';

  let courses: Course[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  const found = $derived(courses.filter((c) => `${c.title} ${c.summary}`.toLowerCase().includes(q.toLowerCase())));

  const reads = latestRead();
  $effect(() => {
    session.me?.id;
    const current = reads.start();
    loading = true;
    error = '';
    all<Course>('/courses')
      .then((list) => { if (current()) courses = list; })
      .catch((e) => { if (current()) error = message(e); })
      .finally(() => { if (current()) loading = false; });
    return () => reads.invalidate();
  });
</script>

<Page title="Catalogue" scenarios="01, 11, 14">
  <Input label="Search courses" type="search" bind:value={q} />
  {#if loading}
    <p>Loading courses...</p>
  {:else if error}
    <p role="alert">{error}</p>
  {:else}
    {#each found as c (c.id)}
      <Box title={c.title}>
        <p>{c.summary}</p>
        <p class="text-sm">{c.org.name}. Current runs: {c.current_runs.length}</p>
        <a class="underline" href="/courses/{c.slug}">Open {c.title}</a>
      </Box>
    {:else}
      <p>No course matches.</p>
    {/each}
  {/if}
</Page>
