<script lang="ts">
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Select from '#lib/components/Select.svelte';
  import Table from '#lib/components/Table.svelte';
  import Guard from '#lib/components/Guard.svelte';
  import { audit, can, db, endGrant, grantRole, names, say } from '#lib/stub/db.svelte.ts';

  const grants = $derived(db.grants);
  const who = $derived(names(grants.map((g) => g.user.id)));
  let email = $state('');
  let found = $state<{ id: string; name: string | null }>();
  // The email the user was found for: a different email needs Find again.
  let foundFor = $state('');
  $effect(() => {
    if (found && email.trim() !== foundFor) found = undefined;
  });
  let role = $state('author');
  let scope = $state('course a3f');
  let reason = $state('');
  // One message per field, tied to its input (scenario 10, audit U22).
  let errors: Record<string, string> = $state({});

  // Only the roles this persona may grant are offered: role.grant:<role> (api.md 5.3, audit U19).
  const all = ['author', 'course_moderator', 'learner', 'forum_moderator', 'repo_reader', 'log_auditor', 'org_admin'];
  const roles = $derived(all.filter((r) => can(`role.grant:${r}`)));
  // learner is granted at Run scope only (api.md flow 4).
  const runScopes = $derived(db.runs.map((r) => `run ${r.short}`));
  const scopes = $derived(role === 'learner' ? runScopes : ['org Example HEI', 'course a3f', ...runScopes]);
  $effect(() => {
    if (roles.length && !roles.includes(role)) role = roles[0];
  });
  $effect(() => {
    if (!scopes.includes(scope)) scope = scopes[0];
  });

  // POST /users/search, exact email. Needs user.read or a role.grant:<role> (api.md 5.1).
  function search() {
    if (!can('user.read') && !roles.length) return say('403 forbidden: you lack user.read and every role.grant permission.');
    errors = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()) ? {} : { email: 'Enter the exact email address.' };
    if (errors.email) return say(`422 validation: ${errors.email}`);
    const u = Object.values(db.users).find((x) => x.email.toLowerCase() === email.trim().toLowerCase());
    found = u && { id: u.id, name: u.legal_name };
    foundFor = email.trim();
    // The search is audited as user.read (api.md 5.1, audit K5).
    audit('user.read', u ? u.id : null, { endpoint: 'POST /users/search', found: !!u });
    if (!u) errors = { email: 'No user has that email.' };
    say(u ? `Found ${u.legal_name}.` : '404 no user has that email.');
  }
  // POST /role-grants
  function grant() {
    if (!found || email.trim() !== foundFor) {
      found = undefined;
      errors = { email: 'Find a user first.' };
      return say('Find a user first.');
    }
    grantRole(found.id, role, scope);
  }
  // POST /role-grants/{id}/end, with a reason
  function end(id: string) {
    errors = reason.trim() ? {} : { reason: 'A reason is required.' };
    endGrant(id, reason);
    if (!errors.reason) reason = '';
  }

  // Live mode (VITE_API_URL set): the same screen on the real API.
  import { live } from '#lib/api/client.ts';
  import LiveRoles from '#lib/live/Roles.svelte';
</script>

{#if live}
  <LiveRoles />
{:else}


<Page title="Role grants" scenarios="13, 14">
  <Guard need="role.read">
    {#if roles.length}
      <Box title="Grant a role">
        <Input label="User's exact email" type="email" bind:value={email} error={errors.email} placeholder="author@students.example.ac.in" />
        <Button onclick={search}>Find</Button>
        {#if found}<p>Selected: {found.name ?? foundFor}</p>{/if}
        <Select label="Role" options={roles} bind:value={role} />
        <Select label="Scope" options={scopes} bind:value={scope} />
        {#if role === 'learner'}<p class="text-sm">A learner grant enrols the user in the run, outside the window and capacity. It is audited.</p>{/if}
        <Button onclick={grant}>Grant</Button>
      </Box>
    {/if}
    <Input label="Reason for ending a grant" bind:value={reason} error={errors.reason} />
    <Table caption="Grants" head={['User', 'Role', 'Scope', 'From', 'Until']}>
      {#each grants as g (g.id)}
        <tr>
          <td>{who.get(g.user.id) ?? g.user.id}</td><td>{g.role}</td><td>{g.scope}</td><td>{g.valid_from}</td>
          <td>{#if g.valid_to}{g.valid_to}{:else if can(`role.grant:${g.role}`)}<Button onclick={() => end(g.id)}>End</Button>{:else}active{/if}</td>
        </tr>
      {/each}
    </Table>
  </Guard>
</Page>
{/if}
