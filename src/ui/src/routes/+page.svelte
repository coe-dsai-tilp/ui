<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import CourseCard from '#lib/components/CourseCard.svelte';
  import Input from '#lib/components/Input.svelte';
  import { current, db } from '#lib/stub/db.svelte.ts';

  let q = $state('');
  const runsOf = (c: (typeof db.courses)[number]) => db.runs.filter((r) => r.course.id === c.id && current(r)).length;
  const found = $derived(db.courses.filter((c) => `${c.title} ${c.summary}`.toLowerCase().includes(q.toLowerCase())));
  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveCatalogue from '#lib/live/Catalogue.svelte';
</script>

{#if live}
  <LiveCatalogue />
{:else}

<Page title="Catalogue" scenarios="01, 11, 14">
  <Input label="Search courses" type="search" bind:value={q} />
  <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
    {#each found as c (c.id)}
      <CourseCard title={c.title} summary={c.summary} org={c.org.name} runs={runsOf(c)} href="/courses/{c.slug}" />
    {:else}
      <p>No course matches.</p>
    {/each}
  </div>
</Page>
{/if}
