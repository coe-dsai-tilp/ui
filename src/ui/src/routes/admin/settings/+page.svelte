<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Guard from '#lib/components/Guard.svelte';
  import { say } from '#lib/stub/db.svelte.ts';
  import { settings } from './stub.ts';

  let list = $state(structuredClone(settings));
  // One message per setting, tied to its input (scenario 10, audit U22).
  let errors: Record<string, string> = $state({});

  // PUT /settings/{key} with If-Match
  function save(key: string, value: string) {
    try {
      JSON.parse(value);
      errors = { ...errors, [key]: '' };
      say(`200 ${key} saved and audited.`);
    } catch {
      errors = { ...errors, [key]: 'Enter a JSON value, for example "P7D" or 2147483648.' };
      say(`422 validation: ${key} needs a JSON value.`);
    }
  }

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveSettings from '#lib/live/Settings.svelte';
</script>

{#if live}
  <LiveSettings />
{:else}


<Page title="Platform settings" scenarios="02, 04a">
  <Guard need="setting.update">
    {#each list as s (s.key)}
      <Box title={s.key}>
        <Input label="Value (JSON)" bind:value={s.value} error={errors[s.key]} />
        <Button onclick={() => save(s.key, s.value)}>Save</Button>
      </Box>
    {/each}
  </Guard>
</Page>
{/if}
