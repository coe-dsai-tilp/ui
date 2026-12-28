<script lang="ts">
  // A run's status, the same word, shown as a coloured badge.
  import Badge from './Badge.svelte';
  let { status }: { status: string } = $props();
  const tone = $derived(
    ['running', 'scheduled', 'completed'].includes(status) ? 'ok'
    : ['submitted', 'enrolling'].includes(status) ? 'warn'
    : status === 'suspended' ? 'alert'
    : 'quiet'
  );
</script>

<Badge {tone}>{status}</Badge>
