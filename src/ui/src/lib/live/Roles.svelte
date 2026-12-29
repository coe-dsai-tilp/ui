<script lang="ts">
  // Role grants (api.md 5.2):
  // - GET /role-grants?scope_type=&scope_id= needs role.read at that scope;
  // - POST /users/search {email} finds a User, with user.read or any role.grant:<role>;
  // - POST /role-grants grants one role, with role.grant:<role> at a containing scope;
  // - POST /role-grants/{id}/end ends one, with a reason.
  // GET /roles lists the role names. The API makes every permission decision.
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Input from '#lib/components/Input.svelte';
  import Select from '#lib/components/Select.svelte';
  import Table from '#lib/components/Table.svelte';
  import { ApiError, all, fieldErrors, get, latestRead, message, post } from '#lib/api/client.ts';
  import { session } from '#lib/api/session.svelte.ts';

  type Grant = {
    id: string;
    user: string;
    role: string;
    scope: { type: string; id: string | null; short: string | null };
    valid_from: string;
    valid_to: string | null;
    active: boolean;
    granted_by: string | null;
  };
  const TYPES = ['platform', 'org', 'course', 'run'];
  const scopeHint: Record<string, string> = { org: 'Org id', course: 'Course slug or id', run: 'Run code (like a3f-0b2) or id' };

  // Which grants are listed.
  let viewType = $state('platform');
  let viewId = $state('');
  let applied = $state({ type: 'platform', id: '' });
  let grants: Grant[] = $state([]);
  let loading = $state(true);
  let error = $state('');

  // Names seen in this session; other users show by id (names need user.read).
  let names: Record<string, string> = $state({});
  const who = (id: string) => (id === session.me?.id ? 'you' : (names[id] ?? id));

  // The grant form.
  let roleNames: string[] = $state([]);
  let email = $state('');
  let found: { id: string; name: string | null } | null = $state(null);
  // The email the user was found for. When the email box changes, that user is
  // no longer the one meant, so Grant needs Find again.
  let foundFor = $state('');
  let lookups = 0;
  $effect(() => {
    if (found && email.trim() !== foundFor) found = null;
  });
  let role = $state('');
  let grantType = $state('run');
  let grantId = $state('');
  let busy = $state(false);
  let errors: Record<string, string> = $state({});
  let note = $state('');

  // A grant that is not active yet because it starts later has not ended.
  const later = (g: Grant) => !g.active && new Date(g.valid_from).getTime() > Date.now() && (!g.valid_to || new Date(g.valid_to).getTime() > Date.now());

  // Ending a grant.
  let reason = $state('');
  let endError = $state('');
  // The grants whose End is out, so each row's button waits for its own answer.
  let ending: Record<string, boolean> = $state({});

  $effect(() => {
    if (!session.me?.id) return;
    get<{ items: { name: string }[] }>('/roles')
      .then((r) => {
        roleNames = r.items.map((x) => x.name).sort();
        if (!roleNames.includes(role)) role = roleNames.includes('author') ? 'author' : (roleNames[0] ?? '');
      })
      .catch(() => { roleNames = []; });
  });

  const listPath = (a: { type: string; id: string }) => {
    const q = new URLSearchParams({ scope_type: a.type });
    if (a.type !== 'platform') q.set('scope_id', a.id);
    return `/role-grants?${q}`;
  };

  const reads = latestRead();
  async function refresh() {
    const current = reads.start();
    const a = applied;
    if (a.type !== 'platform' && !a.id) {
      grants = [];
      error = `Enter the ${scopeHint[a.type].toLowerCase()} to list its grants.`;
      loading = false;
      return;
    }
    loading = true;
    try {
      const items = await all<Grant>(listPath(a));
      if (!current()) return;
      grants = items;
      error = '';
    } catch (e) {
      if (!current()) return;
      grants = [];
      error = e instanceof ApiError && e.status === 403 ? `You cannot read the grants at this scope: ${e.detail || 'role.read is needed.'}` : message(e);
    } finally {
      if (current()) loading = false;
    }
  }
  $effect(() => {
    void applied;
    if (!session.me?.id) return;
    refresh();
    return () => reads.invalidate();
  });

  async function search() {
    errors = {};
    note = '';
    found = null;
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      errors = { email: 'Enter the exact email address.' };
      return;
    }
    // The email this lookup is for, kept before the call: the box may change while
    // the answer is on its way. An answer for an email no longer in the box, or for
    // an older Find, is dropped, so the user shown is always the one the box names.
    const asked = email.trim();
    const n = ++lookups;
    busy = true;
    try {
      const u = await post<{ id: string; name: string | null }>('/users/search', { email: asked });
      if (n !== lookups || email.trim() !== asked) return;
      found = u;
      foundFor = asked;
      names = { ...names, [u.id]: u.name ?? asked };
    } catch (e) {
      if (n !== lookups || email.trim() !== asked) return;
      errors = { email: e instanceof ApiError && e.status === 404 ? 'No user has that email.' : (fieldErrors(e).email ?? message(e)) };
    } finally {
      if (n === lookups) busy = false;
    }
  }

  async function grant() {
    errors = {};
    note = '';
    if (!found || email.trim() !== foundFor) {
      found = null;
      errors = { email: 'Find a user first.' };
      return;
    }
    if (grantType !== 'platform' && !grantId.trim()) {
      errors = { scope: `Enter the ${scopeHint[grantType].toLowerCase()}.` };
      return;
    }
    // Who and what, kept before the call: the form may change while it runs.
    const to = found.id;
    const what = role;
    busy = true;
    try {
      const made = await post<Grant[]>('/role-grants', {
        user: to,
        roles: [what],
        scope: { type: grantType, id: grantType === 'platform' ? null : grantId.trim() }
      });
      note = `Granted ${what} to ${who(to)}${what === 'learner' ? '. They are now enrolled in the run.' : '.'}`;
      // Show the new grant if it is at the scope being listed.
      if (made.some((g) => g.scope.type === applied.type)) await refresh();
    } catch (e) {
      const f = fieldErrors(e);
      errors = { scope: f.scope ?? '', grant: f.scope ? '' : message(e) };
    } finally {
      busy = false;
    }
  }

  async function end(g: Grant) {
    endError = '';
    if (!reason.trim()) {
      endError = 'A reason is required.';
      return;
    }
    if (ending[g.id]) return;
    const why = reason;
    ending = { ...ending, [g.id]: true };
    try {
      const done = await post<Grant>(`/role-grants/${encodeURIComponent(g.id)}/end`, { reason: why.trim() });
      grants = grants.map((x) => (x.id === g.id ? done : x));
      // Clear the reason only if it was not changed while the call was out.
      if (reason === why) reason = '';
    } catch (e) {
      endError = fieldErrors(e).reason ?? message(e);
    } finally {
      const { [g.id]: _, ...rest } = ending;
      ending = rest;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin?next=/staff/roles">Sign in</a> to manage role grants.</p></Page>
{:else}
  <Page title="Role grants" scenarios="13, 14">
    <Box title="Grant a role">
      <Input label="User's exact email" type="email" bind:value={email} error={errors.email} placeholder="author@students.example.ac.in" />
      <Button onclick={search} disabled={busy}>Find</Button>
      {#if found}<p>Selected: {found.name ?? foundFor}</p>{/if}
      <Select label="Role" options={roleNames} bind:value={role} />
      <Select label="Scope" options={TYPES} bind:value={grantType} />
      {#if grantType !== 'platform'}<Input label={scopeHint[grantType]} bind:value={grantId} error={errors.scope} />{:else if errors.scope}<p class="text-sm font-bold">Error: {errors.scope}</p>{/if}
      {#if role === 'learner'}<p class="text-sm">A learner is granted on a run only. It enrols the user, outside the window and capacity, and is audited.</p>{/if}
      <Button onclick={grant} disabled={busy}>Grant</Button>
      {#if errors.grant}<p class="text-sm" role="alert">{errors.grant}</p>{/if}
      {#if note}<p class="text-sm" role="status">{note}</p>{/if}
    </Box>

    <Box title="Grants">
      <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); applied = { type: viewType, id: viewId.trim() }; }}>
        <Select label="Scope" options={TYPES} bind:value={viewType} />
        {#if viewType !== 'platform'}<Input label={scopeHint[viewType]} bind:value={viewId} />{/if}
        <Button type="submit">Show</Button>
      </form>
      <Input label="Reason for ending a grant" bind:value={reason} error={endError} />
      {#if loading}
        <p>Loading...</p>
      {:else if error}
        <p role="alert">{error}</p>
      {:else}
        <Table caption="Grants at {applied.type}{applied.id ? ` ${applied.id}` : ''}" head={['User', 'Role', 'Scope', 'From', 'Until']}>
          {#each grants as g (g.id)}
            <tr>
              <td class="break-all">{who(g.user)}</td><td>{g.role}</td><td>{g.scope.type}{g.scope.short ? ` ${g.scope.short}` : ''}</td><td>{g.valid_from}</td>
              <td>
                {#if g.active || later(g)}
                  <div class="flex flex-wrap items-center gap-2">
                    {#if later(g)}<span>Starts later</span>{/if}
                    {#if g.valid_to}<span>{g.valid_to}</span>{/if}
                    <Button onclick={() => end(g)} disabled={!!ending[g.id]}>End</Button>
                  </div>
                {:else}{g.valid_to ?? 'ended'}{/if}
              </td>
            </tr>
          {:else}
            <tr><td colspan="5">No grants at this scope.</td></tr>
          {/each}
        </Table>
      {/if}
    </Box>
  </Page>
{/if}
