<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import { me } from '#lib/stub/db.svelte.ts';
  let { children } = $props();
</script>

{#if me()}
  {@render children()}
{:else}
  <!-- A heading, like every other page, so the refusal is announced and listed (audit, seen in passing). -->
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin">Sign in</a> to see your account pages.</p></Page>
{/if}
