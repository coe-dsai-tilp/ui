<script lang="ts">
  // A message on a screen: info, ok, or a problem (role alert).
  import type { Snippet } from 'svelte';
  let { tone = 'info', children }: { tone?: 'info' | 'ok' | 'alert'; children: Snippet } = $props();
  const edge = { info: 'border-l-maroon', ok: 'border-l-ok', alert: 'border-l-brand' };
</script>

<div class="rounded-field border border-line border-l-4 {edge[tone]} bg-card px-4 py-3 text-sm" role={tone === 'alert' ? 'alert' : 'status'}>{@render children()}</div>
