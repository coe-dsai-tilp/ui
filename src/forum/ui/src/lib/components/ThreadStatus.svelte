<script lang="ts">
  // A thread's status as a word on a coloured badge: the word carries the meaning, the colour only helps.
  import Badge from './Badge.svelte';
  import { statusName } from '#lib/forum/types.ts';
  let { status }: { status: string } = $props();
  const tone = $derived(
    status === 'open' ? 'ok'
    : status === 'in_progress' ? 'warn'
    : ['hidden', 'removed'].includes(status) ? 'alert'
    : 'quiet'
  );
</script>

<Badge {tone}>{statusName[status] ?? status}</Badge>
