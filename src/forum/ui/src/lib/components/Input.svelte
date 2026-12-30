<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  // error: the message for this field. It is tied to the input for screen readers (scenario 10, audit U22).
  let { label, hint = '', error = '', value = $bindable(''), ...rest }: HTMLInputAttributes & { label: string; hint?: string; error?: string } = $props();
  const uid = $props.id();
</script>

<label class="block">
  <span class="mb-1.5 block text-[13px] font-semibold">{label}</span>
  {#if hint}<span id="{uid}-hint" class="-mt-1 mb-1.5 block text-xs text-muted">{hint}</span>{/if}
  <input
    class="min-h-11 w-full max-w-md rounded-field border bg-card px-3.5 text-[15px] placeholder:text-muted {error ? 'border-brand' : 'border-field focus:border-maroon'}"
    bind:value
    aria-invalid={error ? 'true' : undefined}
    aria-describedby={[hint ? `${uid}-hint` : '', error ? `${uid}-error` : ''].filter(Boolean).join(' ') || undefined}
    {...rest}
  />
</label>
{#if error}<p id="{uid}-error" class="mt-1 text-[13px] font-semibold text-brand">Error: {error}</p>{/if}
