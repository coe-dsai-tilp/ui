<script lang="ts">
  let { label, options, value = $bindable(''), disabled = false }: { label: string; options: string[]; value?: string; disabled?: boolean } = $props();
</script>

<label class="block">
  <span class="mb-1.5 block text-[13px] font-semibold">{label}</span>
  <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px] disabled:opacity-60" bind:value {disabled}>
    {#each options as o (o)}<option value={o}>{o || '(any)'}</option>{/each}
  </select>
</label>
