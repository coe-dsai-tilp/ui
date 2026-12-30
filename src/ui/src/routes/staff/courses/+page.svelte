<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Guard from '#lib/components/Guard.svelte';
  import Table from '#lib/components/Table.svelte';
  import { can, current, db, say } from '#lib/stub/db.svelte.ts';
  import { now, org } from '#lib/stub/data.ts';

  let slug = $state('');
  let title = $state('');
  let summary = $state('');
  // One message per field, tied to its input (scenario 10, audit U22).
  let errors: Record<string, string> = $state({});

  // POST /orgs/{id}/courses
  function create() {
    const e: Record<string, string> = {};
    if (!/^[a-z][a-z0-9-]{2,39}$/.test(slug)) e.slug = 'Slug is 3 to 40 of a-z, 0-9 and hyphen, starting with a letter.';
    else if (db.courses.some((c) => c.slug === slug)) e.slug = 'This slug is taken.';
    if (!title.trim()) e.title = 'A title is required.';
    errors = e;
    if (e.slug === 'This slug is taken.' && !e.title) return say('409 slug is taken.');
    if (Object.keys(e).length) return say(`422 validation: ${Object.values(e).join(' ')}`);
    const n = db.courses.length + 1;
    db.courses.push({ id: `course-${n}`, code: (0xb10 + n).toString(16), slug, org, title, summary, meta: {}, current_runs: [], created_at: now, updated_at: now });
    say('201 course created.');
    slug = title = summary = '';
  }

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveStaffCourses from '#lib/live/StaffCourses.svelte';
</script>

{#if live}
  <LiveStaffCourses />
{:else}


<Page title="Courses" scenarios="04, 14">
  <Guard need="course.update">
    <!-- GET /orgs/{id}/courses: holders of course.update also see Courses with no current Run (api.md 5.3). -->
    <Table caption="Courses of {org.name}" head={['Course', 'Code', 'Current runs', 'Note']}>
      {#each db.courses as c (c.id)}
        {@const n = db.runs.filter((r) => r.course.id === c.id && current(r)).length}
        <tr>
          <td><a class="underline" href="/courses/{c.slug}">{c.title}</a></td><td>{c.code}</td><td>{n}</td>
          <td>{n ? '' : 'No current run. Hidden from the public catalogue.'}</td>
        </tr>
      {/each}
    </Table>
    {#if can('course.create')}
      <Box title="New course in {org.name}">
        <Input label="Slug" bind:value={slug} error={errors.slug} />
        <Input label="Title" bind:value={title} error={errors.title} />
        <Input label="Summary" bind:value={summary} />
        <Button variant="primary" onclick={create}>Create course</Button>
      </Box>
    {/if}
  </Guard>
</Page>
{/if}
