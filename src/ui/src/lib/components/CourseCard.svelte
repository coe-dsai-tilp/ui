<script lang="ts">
  // A course in the catalogue: the same content as the prototype (title, summary, institute and current runs, link), as a card.
  let { title, summary, org, runs, href }: { title: string; summary: string; org: string; runs: number; href: string } = $props();
</script>

<article class="flex flex-col gap-3 rounded-card border border-line bg-card p-5 shadow-card transition-shadow hover:shadow-lift">
  <div>
    <span class="flex size-11 items-center justify-center rounded-lg bg-brand-soft text-maroon" aria-hidden="true">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 21V5M8 7h7M8 11h5" /></svg>
    </span>
  </div>
  <div>
    <h2 class="text-lg leading-snug font-bold">{title}</h2>
    <p class="mt-1 text-sm leading-relaxed text-muted">{summary}</p>
  </div>
  <p class="text-sm text-muted">{org}. Current runs: {runs}</p>
  <div class="mt-auto border-t border-line pt-3">
    <a class="btn-main" {href}>Open {title}</a>
  </div>
</article>
