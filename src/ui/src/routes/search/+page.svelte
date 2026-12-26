<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import { live } from '#lib/api/client.ts';
  import LiveSearch from '#lib/live/Search.svelte';
</script>

{#if live}
  <LiveSearch />
{:else}
  <Page title="Search lessons">
    <p>Lesson search talks to the search service, so it works in live mode only. Run <code>npm run dev:api</code> to use it.</p>
  </Page>
{/if}
