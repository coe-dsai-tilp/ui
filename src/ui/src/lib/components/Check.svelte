<script lang="ts">
  // error: the message for this box. It is tied to the box for screen readers (scenario 10, audit U22).
  let { label, error = '', checked = $bindable(false) }: { label: string; error?: string; checked?: boolean } = $props();
  const uid = $props.id();
</script>

<label class="flex gap-2">
  <input type="checkbox" bind:checked aria-invalid={error ? 'true' : undefined} aria-describedby={error ? `${uid}-error` : undefined} />
  <span>{label}</span>
</label>
{#if error}<p id="{uid}-error" class="text-sm font-bold">Error: {error}</p>{/if}
