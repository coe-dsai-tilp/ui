<script lang="ts">
  // Bottom tab bar on phones (mobile first for learners). Hidden from md up, where the header menu shows.
  import { page } from '$app/state';
  let { links }: { links: [string, string, string][] } = $props();
  // Icon paths (24px, stroke).
  const icons: Record<string, string> = {
    book: 'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 21V5',
    search: 'M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14zM20 20l-4-4',
    play: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM10 8.5v7l5.5-3.5z',
    chat: 'M4 5h16v11H9l-5 4z',
    inbox: 'M4 13l2-8h12l2 8v6H4zM4 13h5l1 2h4l1-2h5',
    flag: 'M5 21V4M5 4h11l-2 4l2 4H5'
  };
  const on = (href: string) => (href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href));
</script>

{#if links.length}
<nav aria-label="Tabs" class="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-card/95 backdrop-blur pb-[env(safe-area-inset-bottom)] md:hidden">
  <ul class="grid" style="grid-template-columns: repeat({links.length}, minmax(0, 1fr))">
    {#each links as [href, label, icon] (href)}
      <li>
        <a {href} aria-current={on(href) ? 'page' : undefined}
          class="flex min-h-14 flex-col items-center justify-center gap-0.5 text-xs no-underline {on(href) ? 'font-bold text-maroon' : 'text-muted hover:text-ink'}">
          <span class="flex h-7 w-14 items-center justify-center rounded-full {on(href) ? 'bg-brand-soft' : ''}"><svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d={icons[icon]} /></svg></span>
          {label}
        </a>
      </li>
    {/each}
  </ul>
</nav>
{/if}
