<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Check from '#lib/components/Check.svelte';
  import { can } from '#lib/stub/db.svelte.ts';
  import { steps } from './stub.ts';

  let done = $state(steps.map(() => false));
</script>

<Page title="Breach incident" scenarios="09">
  <!-- Checked by permission, the same test as the menu link, never by persona name (audit U12). -->
  {#if can('incident.manage') || can('user.suspend')}
    <p class="text-sm">Not modelled in the API yet. A checklist only. The incident record lives in a private ticket tracker, not in the forum service.</p>
    <Box title="Runbook">
      {#each steps as s, i (s)}<Check label={s} bind:checked={done[i]} />{/each}
    </Box>
    <p><a class="underline" href="/admin/audit">Audit events</a> | <a class="underline" href="/admin/users">Suspend a user</a> | <a class="underline" href="/staff/runs">Take a run down</a></p>
  {:else}
    <p>403 forbidden. This needs incident.manage or user.suspend.</p>
  {/if}
</Page>
