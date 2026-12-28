<script lang="ts">
  // Filter chip. selected shows the active filter.
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';
  let { selected = false, children, ...rest }: HTMLButtonAttributes & { selected?: boolean; children: Snippet } = $props();
</script>

<button
  type="button"
  aria-pressed={selected}
  class="min-h-9 rounded-full border px-3.5 text-[13px] {selected ? 'border-ink bg-ink font-semibold text-white' : 'border-field bg-card text-ink hover:bg-page'}"
  {...rest}>{@render children()}</button
>
