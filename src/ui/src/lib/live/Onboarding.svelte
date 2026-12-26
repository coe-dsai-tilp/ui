<script lang="ts">
  import { onDestroy } from 'svelte';
  let mounted = true;
  onDestroy(() => { mounted = false; });
  // POST /users/me/onboarding (api.md 5.1, flow 1). The consent rows name the
  // notices that GET /users/me offers; the API checks every field.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import Page from '#lib/components/Page.svelte';
  import Box from '#lib/components/Box.svelte';
  import Button from '#lib/components/Button.svelte';
  import Check from '#lib/components/Check.svelte';
  import Input from '#lib/components/Input.svelte';
  import { authSnapshot, currentAuth, fieldErrors, message, post } from '#lib/api/client.ts';
  import { load, session } from '#lib/api/session.svelte.ts';
  import { say } from '#lib/stub/db.svelte.ts';

  type Notice = { purpose: string; required: boolean; notice_version: string; notice_sha256: string };
  const notices = $derived(((session.me?.onboarding as { consent_notices?: Notice[] } | undefined)?.consent_notices ?? []) as Notice[]);

  let dob = $state('');
  let apaar = $state('');
  let guardian = $state('');
  // One box per purpose (ConsentPurpose in schema.ts); each starts unticked.
  let ticked: Record<string, boolean> = $state({ platform_use: false, marketing: false });
  let errors: Record<string, string> = $state({});
  let busy = $state(false);

  // The date of birth comes first: a learner under 18 is not offered marketing
  // (audit U20, suggested option), and gives a guardian's email.
  const age = $derived.by(() => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dob)) return null;
    const d = new Date(`${dob}T00:00:00`);
    if (Number.isNaN(d.getTime())) return null;
    const now = new Date();
    return now.getFullYear() - d.getFullYear() - (now < new Date(now.getFullYear(), d.getMonth(), d.getDate()) ? 1 : 0);
  });
  const minor = $derived(age !== null && age < 18);
  const offered = $derived(notices.filter((n) => n.required || !minor));

  function safeNotice(url: string) {
    try { const u = new URL(url); return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null; }
    catch { return null; }
  }

  async function finish() {
    if (busy) return;
    const auth = authSnapshot();
    busy = true;
    errors = {};
    try {
      await post('/users/me/onboarding', {
        date_of_birth: dob || null,
        apaar_abc_id: apaar.trim() || null,
        guardian_email: minor ? guardian.trim() || null : null,
        consents: offered.filter((n) => ticked[n.purpose]).map((n) => ({ purpose: n.purpose, action: 'grant', notice_version: n.notice_version, notice_sha256: n.notice_sha256 }))
      });
      if (!mounted || !currentAuth(auth)) return;
      if (!(await load()) || !mounted || !currentAuth(auth)) return;
      say('On-boarding finished.');
      const next = page.url.searchParams.get('next');
      await goto(next && /^\/(?![/\\])/.test(next) ? next : '/me');
    } catch (e) {
      if (!mounted || !currentAuth(auth)) return;
      errors = fieldErrors(e);
      say(message(e));
    } finally {
      busy = false;
    }
  }
</script>

{#if !session.me}
  <Page title="401 unauthenticated"><p><a class="underline" href="/signin">Sign in</a> first.</p></Page>
{:else if session.me.onboarding.finished}
  <Page title="On-boarding"><p>On-boarding is finished. <a class="underline" href="/me">Go to My learning</a></p></Page>
{:else}
  <Page title="On-boarding" scenarios="02, 03">
    <Input label="Date of birth (YYYY-MM-DD)" bind:value={dob} error={errors.date_of_birth} placeholder="2004-08-15" />
    {#if minor}
      <Input label="Guardian's email" type="email" bind:value={guardian} error={errors.guardian_email} />
    {/if}
    <Input label="APAAR id (optional)" bind:value={apaar} error={errors.apaar_abc_id} />
    <Box title="Consent">
      {#each offered as n (n.purpose)}
        <Check label="{n.required ? 'Required' : 'Optional'}: I agree to {n.purpose.replaceAll('_', ' ')}, as described in the notice" bind:checked={ticked[n.purpose]} />
        <p class="text-sm break-all">Notice: {#if safeNotice(n.notice_version)}<a class="underline" href={safeNotice(n.notice_version)!}>{n.notice_version}</a>{:else}{n.notice_version}{/if}</p>
      {/each}
      {#if errors.consents}<p role="alert">{errors.consents}</p>{/if}
    </Box>
    <Button onclick={finish} disabled={busy}>Finish on-boarding</Button>
  </Page>
{/if}
