<script lang="ts">
  // error: the message for this box. It is tied to the box for screen readers (scenario 10, audit U22).
  let { label, error = '', checked = $bindable(false) }: { label: string; error?: string; checked?: boolean } = $props();
  const uid = $props.id();
</script>

<label class="flex min-h-11 items-start gap-3 py-2">
  <input class="mt-0.5 size-5 shrink-0 accent-brand" type="checkbox" bind:checked aria-invalid={error ? 'true' : undefined} aria-describedby={error ? `${uid}-error` : undefined} />
  <span>{label}</span>
</label>
{#if error}<p id="{uid}-error" class="text-[13px] font-semibold text-brand">Error: {error}</p>{/if}
