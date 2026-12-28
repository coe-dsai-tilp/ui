<script lang="ts">
  // One thread in a list: type, title, who, when, replies, status and due date.
  import ThreadStatus from './ThreadStatus.svelte';
  import Due from './Due.svelte';
  import { ago } from '#lib/forum/api.ts';
  import { typeName, type Thread } from '#lib/forum/types.ts';
  let { thread, showType = true, runName = '' }: { thread: Thread; showType?: boolean; runName?: string } = $props();
  const meta = $derived(
    [
      runName,
      thread.reply_count === null ? '' : `${thread.reply_count} ${thread.reply_count === 1 ? 'reply' : 'replies'}`,
      `last activity ${ago(thread.last_activity_at)}`,
      thread.assignee ? `assigned to ${thread.assignee.display_name}` : ''
    ].filter(Boolean).map((x) => ` · ${x}`).join('')
  );
</script>

<li class="card rounded-card border border-line bg-card p-4 shadow-card transition-colors hover:border-maroon/40 md:p-5">
  <div class="flex flex-wrap items-center gap-2 text-xs">
    {#if showType}<span class="font-semibold tracking-wide text-maroon uppercase">{typeName[thread.type]}</span><span class="text-muted" aria-hidden="true">·</span>{/if}
    <span class="font-mono text-muted">{thread.ref}</span>
    <span class="ml-auto flex flex-wrap gap-1.5"><Due {thread} /><ThreadStatus status={thread.status} /></span>
  </div>
  <h2 class="mt-1.5 text-base leading-snug font-bold"><a class="text-ink no-underline hover:text-maroon hover:underline" href="/threads/{thread.ref}">{thread.title}</a></h2>
  <p class="mt-1 line-clamp-2 text-sm text-muted">{thread.body}</p>
  <p class="mt-2 text-[13px] text-muted"><span class="font-semibold text-ink">{thread.author.display_name}</span>{meta}</p>
</li>
