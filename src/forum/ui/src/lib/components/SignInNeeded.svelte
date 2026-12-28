<script lang="ts">
  // A signed-out visitor is sent to sign in, then back to the same link (ui.md, Links from the platform UI).
  import { page } from '$app/state';
  import { live } from '#lib/forum/api.ts';
</script>

<div class="card rounded-card border border-line bg-card p-5 text-center shadow-card">
  <p class="font-semibold">Sign in to use the forum.</p>
  {#if live}
    <a class="btn-main mt-3" href="/signin?next={encodeURIComponent(page.url.pathname + page.url.search)}">Sign in</a>
  {:else}
    <p class="mt-1 text-sm text-muted">In the prototype, pick a persona in the grey bar above.</p>
  {/if}
</div>
