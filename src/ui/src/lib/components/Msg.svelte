<script lang="ts">
  // Result of the last action. Announced to screen readers (scenario 10).
  import { ui } from '#lib/stub/db.svelte.ts';
</script>

<div role="status" aria-live="polite">
  {#if ui.message}<p class="mb-4 rounded-field border border-line border-l-4 border-l-brand bg-card px-4 py-3 text-sm">{ui.message}</p>{/if}
</div>
