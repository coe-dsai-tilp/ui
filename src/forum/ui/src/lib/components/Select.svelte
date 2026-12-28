<script lang="ts">
  let { label, options, value = $bindable('') }: { label: string; options: string[]; value?: string } = $props();
</script>

<label class="block">
  <span class="mb-1.5 block text-[13px] font-semibold">{label}</span>
  <select class="min-h-11 rounded-field border border-field bg-card px-3 text-[15px]" bind:value>
    {#each options as o (o)}<option value={o}>{o || '(any)'}</option>{/each}
  </select>
</label>
