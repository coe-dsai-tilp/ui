<script lang="ts">
  // On phones each row shows as a small card. The column names reach the cells as CSS
  // variables (--l1, --l2 ...), so the cells themselves stay unchanged.
  import type { Snippet } from 'svelte';
  let { caption, head, children }: { caption: string; head: string[]; children: Snippet } = $props();
  const labels = $derived(head.map((h, i) => `--l${i + 1}: ${JSON.stringify(h)}`).join('; '));
</script>

<div class="stack overflow-x-auto rounded-card border border-line bg-card shadow-card" style={labels}>
  <table class="w-full text-left text-sm [&_td]:border-t [&_td]:border-line [&_td]:px-3 [&_td]:py-2.5 [&_th]:px-3 [&_th]:py-2.5 [&_tbody_tr:hover]:bg-page">
    <caption class="sr-only">{caption}</caption>
    <thead class="bg-page text-xs font-semibold tracking-wide text-muted uppercase"><tr>{#each head as h (h)}<th scope="col">{h}</th>{/each}</tr></thead>
    <tbody>{@render children()}</tbody>
  </table>
</div>
