<script lang="ts">
  // Status label. ok: running, completed. warn: enrolling, waiting. quiet: draft, closed. alert: taken down, error.
  import type { Snippet } from 'svelte';
  let { tone = 'quiet', children }: { tone?: 'ok' | 'warn' | 'quiet' | 'alert'; children: Snippet } = $props();
  const look = {
    ok: 'bg-ok-soft text-ok',
    warn: 'bg-warn-soft text-warn',
    quiet: 'bg-quiet-soft text-muted',
    alert: 'bg-brand-soft text-brand'
  };
</script>

<span class="inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold {look[tone]}">{@render children()}</span>
