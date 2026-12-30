<script lang="ts">
  import type { HTMLTextareaAttributes } from 'svelte/elements';
  // A text box with its label and error tied to it for screen readers (ui.md, Accessibility).
  let { label, hint = '', error = '', value = $bindable(''), ...rest }: HTMLTextareaAttributes & { label: string; hint?: string; error?: string } = $props();
  const uid = $props.id();
</script>

<label class="block" for="{uid}-box">
  <span class="mb-1.5 block text-[13px] font-semibold">{label}</span>
  {#if hint}<span id="{uid}-hint" class="-mt-1 mb-1.5 block text-xs text-muted">{hint}</span>{/if}
</label>
<textarea
  id="{uid}-box"
  class="min-h-28 w-full rounded-field border bg-card px-3.5 py-2.5 text-[15px] placeholder:text-muted {error ? 'border-brand' : 'border-field focus:border-maroon'}"
  bind:value
  aria-invalid={error ? 'true' : undefined}
  aria-describedby={[hint ? `${uid}-hint` : '', error ? `${uid}-error` : ''].filter(Boolean).join(' ') || undefined}
  {...rest}
></textarea>
{#if error}<p id="{uid}-error" class="mt-1 text-[13px] font-semibold text-brand">Error: {error}</p>{/if}
