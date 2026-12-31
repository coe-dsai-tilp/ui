<script lang="ts">
  // Result of the last action. Announced to screen readers (scenario 10).
  // A new message out of sight (scrolled past, as on a phone after Save at the
  // bottom of Manage run) is brought into view, below the sticky header if any.
  import { tick } from 'svelte';
  import { ui } from '#lib/stub/db.svelte.ts';

  let box: HTMLDivElement | undefined = $state();
  // The bottom edge of the header while it sticks to the top (wide screens), else 0.
  function headerBottom() {
    let bottom = 0;
    for (let el = document.querySelector('header') as HTMLElement | null; el && el !== document.body; el = el.parentElement) {
      if (getComputedStyle(el).position === 'sticky') bottom = Math.max(bottom, el.getBoundingClientRect().bottom);
    }
    return bottom;
  }
  // Runs for each say(), also when the same message is said again (a Save
  // refused twice the same way), so it is brought into view each time.
  $effect(() => {
    const m = ui.message;
    const n = ui.said;
    if (!m || !box) return;
    tick().then(() => {
      if (!box || ui.message !== m || ui.said !== n) return;
      const r = box.getBoundingClientRect();
      const top = headerBottom();
      if (r.top >= top && r.bottom <= window.innerHeight) return;
      const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
      window.scrollBy({ top: r.top - top - 8, behavior: reduce ? 'auto' : 'smooth' });
    });
  });
</script>

<div role="status" aria-live="polite" bind:this={box}>
  {#key ui.said}{#if ui.message}<p class="mb-4 rounded-field border border-line border-l-4 border-l-brand bg-card px-4 py-3 text-sm">{ui.message}</p>{/if}{/key}
</div>
