<script lang="ts">
  // GET /courses (api.md 5.3), public.
  import Page from '#lib/components/Page.svelte';
  import CourseCard from '#lib/components/CourseCard.svelte';
  import Input from '#lib/components/Input.svelte';
  import { all, message, latestRead } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';
  import type { Course } from '#lib/api/schema.ts';

  let courses: Course[] = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  const runsOf = (c: (typeof courses)[number]) => c.current_runs.length;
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
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {#each found as c (c.id)}
        <CourseCard title={c.title} summary={c.summary} org={c.org.name} runs={runsOf(c)} href="/courses/{c.slug}" />
      {:else}
        <p>No course matches.</p>
      {/each}
    </div>
  {/if}
</Page>
