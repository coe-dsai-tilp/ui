<script lang="ts">
  // One optional file for a form (ui.md: Report a problem, the grievance form,
  // replies). It is checked here for type and size, and again by the service.
  import { ATTACH_MAX, ATTACH_TYPES, fileProblem, sizeText } from '#lib/forum/types.ts';

  let { file = $bindable(null), label = 'Attach a file (optional)' }: { file: File | null; label?: string } = $props();
  const uid = $props.id();
  let error = $state('');
  let input: HTMLInputElement | undefined = $state();

  function pick(e: Event) {
    const f = (e.currentTarget as HTMLInputElement).files?.[0] ?? null;
    error = fileProblem(f);
    file = error ? null : f;
    if (error && input) input.value = '';
  }
  function clear() {
    file = null;
    error = '';
    if (input) input.value = '';
  }
  // A form that was sent clears its file: show the box empty again.
  $effect(() => {
    if (!file && input && !error) input.value = '';
  });
</script>

<div class="space-y-1.5">
  <label class="block text-[13px] font-semibold" for="{uid}-file">{label}</label>
  <p id="{uid}-hint" class="text-xs text-muted">{Object.values(ATTACH_TYPES).join(', ')}, up to {sizeText(ATTACH_MAX)}. It is checked for viruses before anyone can download it.</p>
  <div class="flex flex-wrap items-center gap-2">
    <input bind:this={input} id="{uid}-file" type="file" accept={Object.keys(ATTACH_TYPES).join(',')} class="max-w-full text-sm file:mr-3 file:min-h-10 file:rounded-field file:border file:border-field file:bg-card file:px-4 file:font-semibold" aria-describedby="{uid}-hint{error ? ` ${uid}-error` : ''}" aria-invalid={error ? 'true' : undefined} onchange={pick} />
    {#if file}<span class="text-[13px] text-muted">{sizeText(file.size)}</span><button type="button" class="text-[13px] font-semibold text-maroon underline" onclick={clear}>Remove the file</button>{/if}
  </div>
  {#if error}<p id="{uid}-error" class="text-[13px] font-semibold text-brand" role="alert">Error: {error}</p>{/if}
</div>
