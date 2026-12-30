<script lang="ts">
  // A card: white, on the grey page.
  import type { Snippet } from 'svelte';
  let { title = '', children }: { title?: string; children: Snippet } = $props();
</script>

<section class="card space-y-3 rounded-card border border-line bg-card p-4 shadow-card md:p-5">
  {#if title}<h2 class="-mx-4 border-b border-line px-4 pb-3 text-base font-bold md:-mx-5 md:px-5">{title}</h2>{/if}
  {@render children()}
</section>
