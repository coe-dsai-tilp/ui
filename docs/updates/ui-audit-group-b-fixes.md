# UI audit fixes: Group B and U45

All 17 Group B findings from the UI audit (`archive/docs/ui-audit-log.md` in
the commons repo) are fixed in the grey-box prototype (`src/ui`), along with
U45 from Group D. The baseline is ui `develop` at e49fad7. `docs/` in the
commons repo is the authority. No requirements were changed, and no styling
was changed.

Not covered here: Group A (design decisions; suggested options are listed
below for review), Group C (later work, including U13, which is F03 in the
verification report), and the 404 shown as text only, with no real HTTP
status. The prototype is a static site on in-memory stub data, so the real
server must still enforce every rule below.

## Summary

| Audit | What was wrong | What it does now | Rule |
|---|---|---|---|
| U1 | An enrolled learner could read and mark items in a suspended Run | Visibility is checked before content and progress; direct item and progress pages refuse; restoring the Run keeps earlier progress | api.md flows 3 and 5 |
| U2 | A draft or submitted Run could be joined from its enrol URL | Enrolment checks the Run's state and visibility, an active account, finished on-boarding, a current revision, the enrolment window and capacity | api.md flow 4 |
| U3 | Enrol and withdraw changed only a status, with no learner grant and no audit | A Run-scope learner grant is created on enrol and ended on withdraw; `enrolment.create`, `enrolment.withdraw`, `role.grant` and `role.revoke` are audited | api.md flow 4, 5.7 |
| U4 | The Run name showed in the title and heading of a Run the viewer may not see | Run, item and enrol pages show a plain "404 not found" before any Run details | api.md flow 3 |
| U5 | Identity correction was shown to anyone with `user.suspend`, shared the suspend reason box, and was not audited | Needs `user.correct_identity`, has its own reason box, writes `user.identity_correct` with the old and new names, and sends the User an `account` Notice | api.md 5.1 |
| U10 | The privacy page said "That processing stops", "202 erasure queued" and "You will be asked to sign in again", though nothing happened | The messages say what the prototype does and what the real system will do | api.md 5.1; API audit A2 |
| U12 | The incidents page checked the persona's name | It checks the permission (`incident.manage` or `user.suspend`), the same test as the menu | UI audit U12; `incident.manage` is reserved for future scope (api.md section 7) |
| U14 | A withdrawn consent vanished on navigation; on-boarding saved no consent | Consents are kept per User in the stub store and audited; on-boarding records `platform_use`, and `marketing` if ticked | api.md 5.1; scenario 02 step 5 |
| U15 | Progress was one global record, could move backwards, disagreed between pages, and never completed | Progress is kept per Enrolment and item, moves forward only, and the list and detail pages agree; the Enrolment completes when every non-hidden item is done, or by "Mark complete" | api.md 5.7 |
| U16 | Forum moderation linked to `/moderation`; rejection notices linked to `/notes/new-thread` | `/queue`, and the staff note thread `/threads/{ref}` | docs/forum/ui.md; api.md section 3, Rejection |
| U18 | Run dates and capacity were free text ("abc" gave NaN); schedule times had no offset; `implied()` compared dates as text | A filled-in date needs an offset and a sensible order; capacity is a whole number or empty; schedule boxes add +05:30; run status and schedule checks compare instants | api.md section 1 |
| U19 | Ending a grant allowed `course.create`; `learner` was allowed at org or course scope and made no Enrolment; the role list showed roles the caller cannot grant; the email search skipped its permission | Ending needs `role.grant:<role>` and a reason; `learner` is offered at Run scope only and creates or reactivates the Enrolment; only grantable roles are listed; search needs `user.read` or a `role.grant` | api.md 5.1, 5.3, flow 4 |
| U22 | Errors were not tied to their fields; the video button's name differed from its text; staff could not preview hidden items | Form errors are tied to their fields; video buttons are named by their visible text; holders of `run.write` or `run.approve` preview hidden items | scenario 10; WCAG 2.5.3; api.md flow 3, row 2 |
| U38 | A suspended or erasure-pending User still saw My learning and progress buttons; suspend and unsuspend wrote no audit and no Notice | My learning is hidden and learning pages give 403 for a non-active account; `user.suspend` and `user.unsuspend` are audited with the reason and the User gets an `account` Notice; Notices and the grievance link stay available | api.md 5.1 |
| U39 | A visitor saw "Accept" on the enrol page; an enrolled learner was offered "Enrol" on an item not yet open | A visitor gets "Sign in to enrol", which returns to the enrol page; an enrolled learner is not offered "Enrol" again | api.md flows 3 and 4; scenario 13 |
| U40 | `run_auditor` items ignored `starts_at`; reactivation kept the old `enrolled_at` and `joined_rev`; the item schedule had no history | The start time is checked for `run_auditor` items; reactivation reuses the Enrolment and its progress and sets `enrolled_at`, `joined_rev` and `source`; the schedule and its history are kept per Run | api.md flows 3 and 4, 5.5 |
| U41 | Revisions were shared across Runs; a first build on a draft repeated revision 1; history reset on leaving the page | Revisions and jobs are kept per Run; the next number never repeats; history stays | api.md 5.5 |
| U45 | README links and the `types` script assumed the commons layout | Links point to the commons docs; the script says where `api.json` is expected, or takes `API_JSON` | UI audit U45 |

## Details

**U1, U2, U4. Run visibility.** One shared check in the stub store decides
whether a Run can be seen. A Run that is draft, submitted or suspended shows
"404 not found" to anyone without `run.write`, `run.approve` or
`run.takedown`, on the Run page, its items, its enrol page and the
learner's progress page. Its name is not shown in the heading or the browser
title. Enrolment runs the same check before anything changes. When a
suspended Run is restored, the learner's progress is still there.

**U3. Enrolment and grants.** Enrolling creates the Enrolment and a learner
grant at Run scope. Withdrawing sets the Enrolment to `withdrawn`, ends the
grant, and keeps the progress. Each step is audited. Enrolling again
reactivates the same Enrolment, so there is only one active learner grant.

**U5. Identity correction.** The "Correct locked identity" box shows only to
a persona with `user.correct_identity` (platform admin). It needs a new name
and its own reason. The audit log gets `user.identity_correct` with the field,
old value, new value and reason, and the User gets a Notice of kind
`account`. Suspend and unsuspend keep their own box.

**U10. Privacy messages.** Withdrawing marketing says
"201 recorded: marketing withdrawn. (Prototype: no mail is sent either way.)".
An erasure request says it is recorded in the prototype only, and that the
real call returns 202 and queues it. The note about signing in again says the
prototype does not show that step yet.

**U12. Incidents access.** The page opens for `incident.manage` or
`user.suspend`: a privacy officer and a platform admin see the runbook, and
other personas get 403. api.md lists `incident.manage` as reserved for future
scope, so this follows the menu link, as the audit asks.

**U14. Consent ledger.** The consent history is kept per User in the shared
stub store, so a withdrawal is still there after moving between pages. Each
grant or withdrawal is audited (`consent.grant`, `consent.withdraw`).
Finishing on-boarding records `platform_use`, and `marketing` only if its box
was ticked.

**U15. Progress.** Progress is stored per Enrolment and item, so two learners
on the same Run have separate progress. An item can move from not started to
in progress to done, and never back. The My learning list and the Enrolment
page show the same count. When every non-hidden item is done, the Enrolment
becomes `completed`. "Mark complete" can also complete it, with an option to
mark the unfinished items done.

**U16. Forum links.** The moderation link goes to the forum's work queue
(`/queue`). A rejection notice links to the staff note thread for that Run
(`/threads/{ref}`).

**U18. Dates and capacity.** A run date that is filled in must be ISO 8601
with an offset, such as `2027-01-05T09:00:00+05:30`; otherwise that field gets
a 422. The day must also exist in its month, so `2027-02-30` is refused
(added 2026-12-23, claims audit K3). A date may be left empty, for example
"ends at" for a self-paced run.
Enrolment must close after it opens, and a run must end after it starts.
Capacity must be a whole number, or empty for no limit. The item schedule
boxes have no offset of their own, so +05:30 (IST) is added when the times are
compared and saved. Run status (`implied()`) and these checks compare instants,
so `2027-01-05T03:30:00Z` and `2027-01-05T09:00:00+05:30` are the same time.

**U19. Roles screen.** Only the roles the caller holds `role.grant:<role>` for
are offered; with none, the grant box is hidden. Searching by email needs
`user.read` or a `role.grant`, and matches the exact address in any case. A
`learner` grant is offered at Run scope only. It creates the Enrolment with
source `admin`, or reactivates a withdrawn or removed one (setting
`enrolled_at`, `joined_rev` and `source`), outside the window and capacity; an
active or completed Enrolment gives 409. It is audited (`role.grant`,
`enrolment.create` or `enrolment.reactivate`). Ending a grant needs
`role.grant:<role>` and a reason; the grant is ended, not deleted, and is
audited (`role.revoke`). Ending a learner grant sets its Enrolment to
`removed` (`enrolment.remove`).

**U22. Accessibility and staff preview.** `Input` and `Check` take an `error`
and tie it to the field with `aria-invalid` and `aria-describedby`. Errors are
tied this way in on-boarding, profile, admin users, admin settings, new
course, new run, run settings, run actions, revisions (note, commit SHA and
schedule) and the roles screen. The erasure button on the privacy page stays
disabled until both boxes are ticked, so it shows no error there. The video
buttons read "Play or pause" and "Captions", and that text is their accessible
name. Holders of `run.write` or `run.approve` (the author, moderator and org
admin personas) see hidden items in the outline and can open them as a staff
preview; learners and other personas do not see them.

**U38. Suspended accounts.** For a suspended or erasure-pending User, the My
learning link is hidden, and opening My learning or an item directly gives
"403 user-suspended". Suspending and unsuspending need a reason, are audited
as `user.suspend` and `user.unsuspend`, and send the User an `account`
Notice. Notices and the grievance link stay available. After unsuspending,
learning is available again.

**U39. Enrol page.** A visitor does not see "Accept and enrol". They get
"Sign in to enrol", and after signing in they come back to the enrol page.
A learner who is already enrolled sees "Already enrolled" with a link to the
Run, and an item that has not opened yet does not offer "Enrol".

**U40. Schedule and reactivation.** An item for the `run_auditor` audience is
closed until its `starts_at`. Saving the schedule on the revisions page keeps
it for that Run only, and each change is listed in "Item schedule history"
with the old and new times; the history stays after leaving the page.
Reactivating an Enrolment keeps the same row and its progress, and sets
`enrolled_at`, `joined_rev` (the current revision) and `source`.

**U41. Revisions.** Revisions are kept per Run in the stub store, newest
first, and appending writes `revision.append` to the audit log. A Run with no
current revision shows none, so its first build is revision 1. The next number
is one more than the highest kept, so a number is never used twice. Jobs,
including failed ones, show only on their own Run. The history stays after
leaving the page.

**U45. Docs links.** The README links to `docs/conduct-ui.md` and
`docs/forum/ui.md` in the commons repo, so they work from both repos.
`npm run types` reads `src/API/api.json` in the commons layout, or the path in
`API_JSON`, and says clearly when it cannot find it.

## Group A: suggested options for decision

Group A of the audit holds design decisions that matter even for a demo. They
come from the design in `docs/`, not from the code, so they need a decision
before any change. **Nothing below is implemented.** These are proposals for
review; once a decision is made, `docs/` is updated first and the prototype
follows.

### U8. The verify page shows the holder's legal name to anyone

- **Audit:** the verify page answers a serial with the legal name, course, Run
  and date, with no sign-in. Serials such as `CMN-2026-000042` can be
  enumerated to collect legal names once the data is real.
- **Docs today:** scenario 05 step 8 asks for exactly this (valid or not, legal
  name, course, Run, date). Rate limiting is an open question in scenario 05.
- **Options:**
  1. Show only valid or not, course, Run and date. The holder shares the name
     separately, or an HEI confirms it through its own flow (scenario 06, future).
  2. Keep the name, but only when the person checking also enters it, and
     answer "matches" or "does not match".
  3. Keep the current design and add rate limiting.
- **Suggested:** option 1, as the audit proposes, with rate limiting as well.
  It needs a change to scenario 05 step 8. The verify page is marked future,
  so the prototype change is small.

### U9. A minor has no guardian consent step

- **Audit:** on-boarding only collects the guardian's email, and the minor can
  enrol at once. The consent record shows `source: web` and `given_by: null`.
  The minor check is a client-side date compare; the server must enforce it.
- **Docs today:** they disagree. Scenario 03 describes a guardian invite,
  verifiable consent with `given_by` set to the guardian, and minor settings.
  api.md (section 7, item 14, revised 2026-12-16) makes the guardian model future
  work: a minor may enrol, and the guardian is only told.
- **Options:**
  1. Keep the 2026-12-16 decision, and mark scenario 03's guardian steps as
     future, so the docs agree with each other.
  2. Model a simulated guardian consent step in the prototype now, without a
     guardian login.
  3. Hold minor enrolment until the guardian model is built.
- **Suggested:** option 1 now, with the prototype saying plainly that guardian
  consent is not yet modelled; then option 2 when the guardian model is
  scheduled. Either way, the server enforces the age check.

### U20. Minors and marketing

- **Audit:** the marketing opt-in is offered before the date of birth is
  entered, and a minor can "Allow marketing" on the privacy page. The guard
  against an Aadhaar-like number covers only the APAAR field.
- **Docs today:** scenario 03 says no tracking-based ads and no behavioural
  profiling for a minor. The docs do not say whether a minor may opt in to
  marketing. Scenario 02 says an Aadhaar number is refused in any field.
- **Options:**
  1. Ask for the date of birth before any consent. For a minor, do not offer
     marketing at all.
  2. Allow marketing for a minor only with guardian consent (depends on U9).
- **Suggested:** option 1. Separately, apply the Aadhaar-like number guard to
  every free-text field, as scenario 02 says.

### U27. Withdrawing core consent is harder than giving it

- **Audit:** core consent withdrawal needs two ticks, a 7-day grace period and
  re-authentication, while marketing withdraws in one click. Only an admin can
  stop a pending erasure.
- **Docs today:** scenario 08 says withdrawal must be as easy as giving
  consent (DPDP). The erasure design (api.md 5.1) and `sop-erasure-cancel.md`
  are documented decisions that make erasure irreversible, with a grace period.
- **Options:**
  1. Separate the two: withdrawing core consent is one step, like giving it,
     and it stops processing; erasure stays a separate, confirmed request.
  2. Keep the current flow and record why it is acceptable under DPDP.
- **Suggested:** option 1, with a legal check. The two ticks and the grace
  period exist to prevent an irreversible erasure by mistake, which a simple
  withdrawal does not need.

### Also to confirm

The audit's five assumptions: the UI is a demo, auth is not built, no real
personal data enters it, it is shown privately, and whether the real UI will
be built from this code. If any is wrong, Group C items become work items.
Before any shared or hosted build, the audit asks for three guards from Group
C: remove or gate the persona switcher (U6, U7), set security headers (U23),
and settle the token design (U25).

## Files

Changed:

- `src/ui/src/lib/stub/db.svelte.ts`: Run visibility, enrolment and learner grants, progress, account suspension, item schedules, consents, identity correction, role grants, revisions and jobs per Run, time comparison, staff preview, forum links
- `src/ui/src/lib/stub/data.ts`: seed consents, revisions per Run, and the learner grant for the completed enrolment
- `src/ui/src/lib/components/Input.svelte`, `Check.svelte`: field errors (U22)
- `src/ui/src/routes/+layout.svelte` (U16, U38)
- `src/ui/src/routes/admin/incidents/+page.svelte` (U12)
- `src/ui/src/routes/admin/settings/+page.svelte` (U22)
- `src/ui/src/routes/admin/users/+page.svelte` (U5, U22, U38)
- `src/ui/src/routes/me/+page.svelte` (U1, U3, U15, U38)
- `src/ui/src/routes/me/enrolments/[id]/+page.svelte` (U1, U15, U38)
- `src/ui/src/routes/me/privacy/+page.svelte` (U10, U14)
- `src/ui/src/routes/me/profile/+page.svelte` (U22)
- `src/ui/src/routes/onboarding/+page.svelte` (U14, U22)
- `src/ui/src/routes/runs/[id]/+page.svelte` (U1, U4, U22, U38, U39)
- `src/ui/src/routes/runs/[id]/enrol/+page.svelte` (U2, U4, U38, U39)
- `src/ui/src/routes/runs/[id]/items/[item]/+page.svelte` (U1, U15, U22, U38, U39, U40)
- `src/ui/src/routes/staff/courses/+page.svelte` (U22)
- `src/ui/src/routes/staff/roles/+page.svelte` (U19, U22)
- `src/ui/src/routes/staff/runs/+page.svelte` (U22)
- `src/ui/src/routes/staff/runs/[id]/+page.svelte` (U18, U22)
- `src/ui/src/routes/staff/runs/[id]/revisions/+page.svelte` (U18, U22, U40, U41)
- `src/ui/README.md`, `src/ui/scripts/types.js` (U45)
- `src/ui/scripts/smoke.js`: absent checks and 18 new behaviour checks

Added:

- `src/ui/.gitignore` (`node_modules/`, `.svelte-kit/`, `build/`), so installed and built files are not committed
- `src/ui/scripts/learning-audit.py`: 47 browser checks for U1 to U4, U15 and U38 to U40
- `src/ui/scripts/learning-smoke-replay.py`: replays every `smoke.js` check in Playwright
- `src/ui/scripts/combined-admin-audit.py`: 48 browser checks for the admin, privacy, accessibility, roles and revisions fixes, and the further fixes below
- `src/ui/scripts/scenario-regression.py`: the 67-entry scenario matrix of the verification report, adapted to the corrected screens
- `docs/updates/ui-audit-group-b-fixes.md`: this file
- `src/ui/scripts/click-audit.py` (added 2026-12-23): the 69 click-through checks described under Testing
- `docs/updates/ui-final-verification.md`: the further fixes after integration and their results

Docs updated to match, with the old records kept as written:

- `docs/updates/ui-verification-report.md`: a dated update that maps F01 to F08 and S01 to S04 to these fixes; F03 is still open
- `docs/updates/UI Sync Checklist.md`: corrects the claim that `/admin/incidents` was in sync (U12), and adds iteration 3
- `docs/updates/ui-verification-changelog.md`: this update, and the 41/41 smoke line made consistent with the verification report
- `docs/updates/ui-verification-status-todo.md`: what is done and what is still pending

Removed (now unused): `src/ui/src/routes/me/privacy/stub.ts`,
`src/ui/src/routes/staff/runs/[id]/revisions/stub.ts`.

## Testing

All checks below were run on 2026-12-22 on the combined code, including the
further fixes at the end of this file, on a copy of ui `develop` with these
files applied. Results after the claims audit fixes of 2026-12-23 are in
[ui-final-verification.md](ui-final-verification.md).

| Check | Result |
|---|---|
| `npm run check` | 0 errors, 0 warnings |
| `npm run build` | Passes |
| `npm run smoke` | 59 of 59 |
| `scripts/learning-smoke-replay.py` (the same 59 checks in Playwright) | 59 of 59, no page errors |
| `scripts/learning-audit.py` (U1 to U4, U15, U38 to U40) | 47 of 47, no page errors |
| `scripts/combined-admin-audit.py` | 48 of 48, no page errors |
| Click-through tests for U5, U10, U12, U14, U16, U18, U19, U22, U41 (in the repo since 2026-12-23 as `scripts/click-audit.py`) | 69 of 69, no browser console errors |
| Every page as every persona (42 pages, 12 personas, 504 loads) | No page errors, console errors, or "NaN" or "undefined" on screen |

`smoke.js` has 59 checks: the 41 original checks and 18 new behaviour checks.
A check can require that text is **absent**. The 18 new behaviour checks
cover U5, U10, U12, U14, U16, U18, U19, U22 and U41; for example, that an org
admin is not offered `course_moderator` (U19), that a draft Run shows no
revisions from another Run (U41), and that the old `/moderation` link is gone
(U16).

`learning-audit.py` drives the persona switcher and the page controls,
moving between pages without a reload so the stub data is kept. It checks
what is shown and what is absent, the audit rows, the grants and the progress
counts. Its 47 checks covered:

- **U1, U2, U4:** draft and suspended Runs give a plain 404 on the Run, enrol and item pages; an author can still see a draft; a suspended Run blocks items and progress; restoring keeps progress.
- **U3:** enrolling shows the Enrolment and an active learner grant, with `enrolment.create` and `role.grant` audited; withdrawing keeps progress, ends the grant, and is audited; after re-enrolling there is exactly one active grant.
- **U15:** progress does not move backwards; the list and detail pages agree; a second learner has separate progress; "Mark complete" and finishing all items both complete the Enrolment.
- **U38:** for a suspended User the My learning link is hidden and learning pages give 403; the Notice and grievance link remain; suspend and unsuspend are audited; an erasure-pending User is also refused.
- **U39:** a visitor gets only "Sign in to enrol", which returns to the enrol page; an enrolled learner is not offered "Enrol" again.
- **U40:** a `run_auditor` item is closed before its start and open after it; the schedule history is recorded, stays after leaving the page, and does not show on another Run; reactivation keeps the Enrolment and its progress and audits the current `joined_rev`.

The 69 click-through tests (`scripts/click-audit.py`) covered:

- **U5:** the box shows for a platform admin and not for an org admin; a reason is required; the name changes; the audit has the old and new names; the user gets the account Notice.
- **U10:** the withdraw and erasure messages make no false claims.
- **U12:** a platform admin and a privacy officer see the runbook; all other personas, including a visitor, get 403.
- **U14:** a withdrawal is still listed after leaving the page, and is audited; on-boarding records both consents.
- **U16:** the moderation link is `/queue`; a rejection notice links to a `/threads/note-…` thread.
- **U18:** a date without an offset, "abc" as capacity, and an end before a start are each refused on their field; a valid save works; `03:30Z` is treated as `09:00 IST`; a schedule ending before it starts is refused.
- **U19:** only grantable roles; the email search; learner at Run scope only; the grant enrols; a second grant and a completed enrolment give 409; ending needs a reason; the grant is ended, not deleted; all audited.
- **U22:** errors tied to their fields in each form listed above, and cleared after a valid save; an author previews and opens a hidden item; a learner does not see it; the video button's name is its text.
- **U41:** a draft Run's first build is revision 1, then 2; another Run keeps its own history and continues at 3; history stays after leaving; a failed build shows only on its own Run.

U45 was checked by running `npm run types`: without `api.json` it prints where
the file is expected and stops; with `API_JSON` set to the commons `api.json`
it writes `schema.ts` unchanged.

### Run the tests

From `src/ui`: `npm ci`, `npm run check`, `npm run build`, then `npm run smoke`.
For the Python scripts, install Playwright (`pip install playwright`),
start `npm run preview -- --host 127.0.0.1 --port 4399`, and in another
terminal set `UI_BASE=http://127.0.0.1:4399` (and `CHROMIUM` if you want a
particular browser), then run `python scripts/learning-audit.py`,
`python scripts/learning-smoke-replay.py`,
`python scripts/combined-admin-audit.py` and `python scripts/click-audit.py`.
[ui-final-verification.md](ui-final-verification.md) also covers
`scenario-regression.py`.

These tests use the prototype's stub data only. No real API, sign-in, email
or database was tested.

## Further fixes after integration

Capacity is limited to a safe whole number (U18). Ending a learner grant also
removes a completed or certified Enrolment (U19). An admin learner grant is
refused on a draft, submitted or suspended Run, or one with no current revision
(U19, U2). The staff Run and revisions pages give a plain 404 for a Run the
viewer may not see (U4). Details and results are in
[ui-final-verification.md](ui-final-verification.md).

The fixes from the claims audit of 2026-12-23 (K1 to K8) are listed in
[ui-final-verification.md](ui-final-verification.md).
