<script lang="ts">
  // Every screen starts with a title band: title, scenarios and a short maroon line.
  import type { Snippet } from 'svelte';
  let { title, scenarios = '', children }: { title: string; scenarios?: string; children: Snippet } = $props();
</script>

<svelte:head><title>TIET Online Courses | {title}</title></svelte:head>
<div class="title-band relative mb-6 -mt-5 ml-[calc(50%-50vw)] w-screen border-b border-line bg-card md:-mt-6">
  <div class="title-inner mx-auto max-w-(--page-w,56rem) px-4 py-5 md:px-6 md:py-6">
    <h1 class="text-2xl leading-tight font-bold tracking-tight md:text-[28px]">{title}</h1>
    <div class="mt-2 flex items-center gap-3">
      <span class="h-[3px] w-10 rounded-full bg-maroon" aria-hidden="true"></span>
      {#if scenarios}<p class="text-xs font-medium text-muted">Scenarios {scenarios}</p>{/if}
    </div>
  </div>
</div>
<div class="space-y-4">{@render children()}</div>
