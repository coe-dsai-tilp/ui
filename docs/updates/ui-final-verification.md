# Final combined UI verification

## Scope and baseline

The merged code was checked against ui `develop` at e49fad7, the commons API
and data model, the scenarios and the UI audit. No API or requirements were
changed.

## Further fixes after integration (2026-12-22)

| Item | Issue found | Fix |
|---|---|---|
| U18, U22 | A 400-digit capacity was accepted and stored as Infinity. | Capacity must be a non-negative safe whole number; otherwise the field shows a 422 error tied to it. |
| U19 | Ending the learner grant of a completed Enrolment left it as completed. | Ending a learner grant sets an enrolled, completed or certified Enrolment to `removed`, as api.md flow 4 says. Progress is kept. |
| U19, U2 | An admin learner grant could enrol a learner in a draft, submitted or suspended Run, or one with no current revision. | These are refused. The admin grant bypasses the enrolment window and capacity, as api.md flow 4 says. It did not check the User; that was fixed on 2026-12-23 (claims audit K1). |
| U4 | The staff Run page and its revisions page, opened directly, showed the title of a Run the viewer may not see. | Both pages give a plain "404 not found" before any heading or browser title. |

## Fixes from the claims audit (2026-12-23)

The claims audit is in [../audit/audit-log-20261223T042702.md](../audit/audit-log-20261223T042702.md).

| Item | Issue found | Fix |
|---|---|---|
| K1 | An admin learner grant enrolled a suspended or not on-boarded User. | Refused, following api.md flow 4 step 1 _(assumed reading)_. |
| K2 | A schedule save on a draft with no revision created revision 1 with no content. | A schedule save needs a current revision. |
| K3 | An impossible date such as `2027-02-30T09:00:00+05:30` was saved, and read as 2 March. | A run date must also be a real day and time: the day must exist in its month, the time must be in range, and the offset must be between -14:00 and +14:00 (so +14:59 is refused). 29 February is accepted in a leap year. |
| K4 | A learner whose Enrolment was completed got no notice when the Run was taken down. | The paused and restored notices go to every learner who holds the learner grant: enrolled, completed or certified (scenario 12 step 6). |
| K5 | The sync checklist said legal names show only with `user.read`, but the email search shows them to a `role.grant` holder. The search wrote no audit event. | The checklist line is corrected, since the screen follows `POST /users/search` (api.md 5.1). Each search is audited as `user.read`. |
| K6 | The scenario 12 "Notice to learner" step read the page before Notices loaded, so it failed every time. The script exited with 0 on a failure. | The step waits for the Notices heading. The script exits with 1 when a step fails or is blocked. |
| K7 | The paused notice check passed without a takedown, because the seed data already holds such a notice. | The check counts the paused notices before and after the takedown and needs exactly one new one. |
| K8 | The `src/ui` README listed three forum links. | It now also lists `/queue` and `/threads/{ref}`. |
| Seen in passing | On `/admin/users`, "Correct" with a name and no reason cleared the typed name. | The boxes are cleared only after a correction is made. |
| Seen in passing | The "401 unauthenticated" box on the `/me` pages had no heading. | It is a page with the heading "401 unauthenticated". |
| Seen in passing | The Python scripts ran `/tmp/chromium` when `CHROMIUM` was unset. | They use `CHROMIUM` if set, else `chromium` on the path, else Playwright's own Chromium. |
| Seen in passing | `scenario-regression.py` took screenshots. | Screenshots are taken only when `SCREENSHOTS=1` is set. |
| Section C | The 69 click-through tests had no script in the repo. | The original checks, run on 2026-12-22, are now `src/ui/scripts/click-audit.py`, with the same assertions. They pass 69 of 69 on the 2026-12-22 merge commit `d7e9e2a`. Two changes were made so they run on current code: they read `UI_BASE` like the other scripts, and the U19 grant steps use the on-boarded `minor` persona, because a grant to `newuser` is now refused (K1). The checks for K3 to K5 and the page fixes are new, in `combined-admin-audit.py`. |
| Found while testing | The app had no icon, so browsers asked for `/favicon.ico` and got a 404 in the console. | `app.html` declares an empty icon. No image is added. |
| Found while testing | The docstring of `combined-admin-audit.py` listed U1 to U4, U15 and U38 to U40, the findings of `learning-audit.py`. | It now lists the findings this script checks. |

## Results (2026-12-23)

| Check | Result |
|---|---|
| `npm run check` | 0 errors, 0 warnings |
| `npm run build` | Passes |
| `npm run smoke` | 60 of 60 |
| `scripts/learning-audit.py` (U1 to U4, U15, U38 to U40) | 47 of 47, no page errors |
| `scripts/learning-smoke-replay.py` (the smoke checks in Playwright) | 60 of 60, no page errors |
| `scripts/combined-admin-audit.py` (U4, U5, U10, U12, U14, U16, U18, U19, U22, U41, K1 to K5, and the two page fixes) | 65 of 65, no page errors |
| `scripts/click-audit.py` (U5, U10, U12, U14, U16, U18, U19, U22, U41) | 69 of 69, no browser console errors |
| `scripts/scenario-regression.py` (the 67-entry scenario matrix of the verification report, adapted to the corrected screens) | 61 pass, 0 fail, 0 blocked, 6 scope entries |

The suites overlap, so their totals are not separate requirements. Every
script exits with 1 when a check fails.

The six scope entries are: institution verification (deferred), re-authentication
before erasure (U13, deferred to Group C), forum processing and incident
submission (out of scope), and real screen-reader and media testing and
cross-scope author permissions (partial).

Not tested: a real API, sign-in, data persistence, HTTP status codes, media or
mail. The Group A decisions and the Group C items remain open.

## Run the tests

The simplest way, from `src/ui` after `npm ci`:

```
pip install playwright
sh scripts/run-browser-tests.sh
```

It builds the app, serves it on port 4399 (or `PORT`), checks that the app is
what answers there, runs the five Python suites, and stops the server. If
another server holds the port, it stops with a message instead of reporting
every check as blocked.

To run the steps by hand:

From `src/ui`: `npm ci`, `npm run check`, `npm run build`, then
`npm run preview -- --host 127.0.0.1 --port 4399`. In another terminal,
install Playwright (`pip install playwright`), set `UI_BASE` to
`http://127.0.0.1:4399`, and run:

- `python scripts/learning-audit.py`
- `python scripts/learning-smoke-replay.py`
- `python scripts/combined-admin-audit.py`
- `python scripts/click-audit.py`
- `python scripts/scenario-regression.py`

`CHROMIUM` may name a browser; otherwise `chromium` on the path is used, or
Playwright's own Chromium (`playwright install chromium`).
`scenario-regression.py` writes its results to `scenario-results/`, which Git
ignores. Set `SCREENSHOTS=1` to keep its evidence screenshots there too. The
tests use the prototype's stub data only.
