<script lang="ts">
  // A due date in words, with "Overdue" as text when it has passed (ui.md: colour is never the only sign).
  import { date } from '#lib/forum/api.ts';
  import { isOverdue, type Thread } from '#lib/forum/types.ts';
  let { thread }: { thread: Thread } = $props();
  const late = $derived(isOverdue(thread));
  const soon = $derived(!late && !!thread.due_at && new Date(thread.due_at).getTime() - Date.now() < 3 * 86400_000 && ['open', 'in_progress'].includes(thread.status));
</script>

{#if thread.due_at && ['open', 'in_progress'].includes(thread.status)}
  <span class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold {late ? 'bg-brand-soft text-brand' : soon ? 'bg-warn-soft text-warn' : 'bg-quiet-soft text-muted'}">
    {late ? 'Overdue' : 'Due'} {date(thread.due_at)}
  </span>
{/if}
