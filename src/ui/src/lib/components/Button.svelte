<script lang="ts">
  // variant="primary" for the main action of a screen (one per screen); the rest stay secondary.
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';
  let { children, variant = 'secondary', ...rest }: HTMLButtonAttributes & { children: Snippet; variant?: 'primary' | 'secondary' } = $props();
  const look = {
    primary: 'border-maroon bg-maroon text-white hover:border-maroon-deep hover:bg-maroon-deep',
    secondary: 'border-field bg-card text-ink hover:border-maroon hover:text-maroon'
  };
</script>

<button
  type="button"
  class="inline-flex min-h-11 items-center justify-center rounded-field border px-5 text-[15px] font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 {look[variant]}"
  {...rest}>{@render children()}</button
>
