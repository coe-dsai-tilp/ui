<script lang="ts">
  // The files of a thread or a reply. A file can be downloaded only once the
  // scanner has found it clean; until then it says so, in words.
  import { api, errorText } from '#lib/forum/api.ts';
  import { sizeText, type Attachment } from '#lib/forum/types.ts';

  let { files, label = 'Files' }: { files: Attachment[]; label?: string } = $props();
  let busy = $state('');
  let failed: Record<string, string> = $state({});

  async function open(f: Attachment) {
    if (busy) return;
    busy = f.id;
    failed = { ...failed, [f.id]: '' };
    try {
      const url = await api.download(f.id);
      const a = document.createElement('a');
      a.href = url;
      a.download = f.name;
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (e) {
      failed = { ...failed, [f.id]: errorText(e) };
    } finally {
      busy = '';
    }
  }
  const scanText: Record<Attachment['scan_status'], string> = {
    pending: 'Being checked for viruses. It can be downloaded once it is clean.',
    blocked: 'Blocked: it did not pass the virus check.',
    clean: ''
  };
</script>

{#if files.length}
  <ul class="mt-3 space-y-2" aria-label={label}>
    {#each files as f (f.id)}
      <li class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-field border border-line bg-page px-3 py-2 text-[13px]">
        <span class="min-w-0 font-semibold break-all text-ink">{f.name}</span>
        <span class="text-muted">{sizeText(f.size_bytes)}</span>
        {#if f.scan_status === 'clean'}
          <button type="button" class="ml-auto font-semibold text-maroon underline" disabled={busy === f.id} onclick={() => open(f)}>{busy === f.id ? 'Opening...' : `Download ${f.name}`}</button>
        {:else}
          <span class="w-full text-muted {f.scan_status === 'blocked' ? 'font-semibold text-brand' : ''}">{scanText[f.scan_status]}</span>
        {/if}
        {#if failed[f.id]}<span class="w-full font-semibold text-brand" role="alert">{failed[f.id]}</span>{/if}
      </li>
    {/each}
  </ul>
{/if}
