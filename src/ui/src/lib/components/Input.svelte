<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  // error: the message for this field. It is tied to the input for screen readers (scenario 10, audit U22).
  let { label, error = '', value = $bindable(''), ...rest }: HTMLInputAttributes & { label: string; error?: string } = $props();
  const uid = $props.id();
</script>

<label class="block">
  <span class="block text-sm">{label}</span>
  <input
    class="w-full max-w-md border border-gray-500 px-2 py-1"
    bind:value
    aria-invalid={error ? 'true' : undefined}
    aria-describedby={error ? `${uid}-error` : undefined}
    {...rest}
  />
</label>
{#if error}<p id="{uid}-error" class="text-sm font-bold">Error: {error}</p>{/if}
