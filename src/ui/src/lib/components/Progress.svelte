<script lang="ts">
  // A bar for progress already shown in words next to it, so it is hidden from screen readers.
  let { done, total }: { done: number; total: number } = $props();
  const pct = $derived(total ? Math.round((done / total) * 100) : 0);
</script>

<div class="mt-1.5 h-1.5 w-full min-w-16 overflow-hidden rounded-full bg-quiet-soft" aria-hidden="true">
  <div class="h-full rounded-full {pct === 100 ? 'bg-ok' : 'bg-gold'}" style="width: {pct}%"></div>
</div>
