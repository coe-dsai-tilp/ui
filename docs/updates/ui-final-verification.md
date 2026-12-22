# Final combined UI verification, 22 December 2026

## Scope and baseline

The merged code was checked against ui `develop` at e49fad7, the commons API
and data model, the scenarios and the UI audit. No API or requirements were
changed.

## Further fixes after integration

| Item | Issue found | Fix |
|---|---|---|
| U18, U22 | A 400-digit capacity was accepted and stored as Infinity. | Capacity must be a non-negative safe whole number; otherwise the field shows a 422 error tied to it. |
| U19 | Ending the learner grant of a completed Enrolment left it as completed. | Ending a learner grant sets an enrolled, completed or certified Enrolment to `removed`, as api.md flow 4 says. Progress is kept. |
| U19, U2 | An admin learner grant could enrol a learner in a draft, submitted or suspended Run, or one with no current revision. | These are refused. The admin grant still bypasses only the enrolment window and capacity, as api.md flow 4 says. |
| U4 | The staff Run page and its revisions page, opened directly, showed the title of a Run the viewer may not see. | Both pages give a plain "404 not found" before any heading or browser title. |

## Results

| Check | Result |
|---|---|
| `npm run check` | 0 errors, 0 warnings |
| `npm run build` | Passes |
| `npm run smoke` | 59 of 59 |
| `scripts/learning-audit.py` (U1 to U4, U15, U38 to U40) | 47 of 47, no page errors |
| `scripts/learning-smoke-replay.py` | 59 of 59, no page errors |
| `scripts/combined-admin-audit.py` (admin, privacy, accessibility, roles, revisions, and the fixes above) | 48 of 48, no page errors |
| `scripts/scenario-regression.py` (the 67-entry scenario matrix of the verification report, adapted to the corrected screens) | 60 to 61 pass, 6 scope entries; see below |

The suites overlap, so their totals are not separate requirements.

In `scenario-regression.py`, one step of scenario 12 ("Notice to learner") can
fail because it reads the page before the Notices page has loaded. Checked by
hand, the notice is shown. The script also exits with 0 when a step fails, so
read its output rather than its exit code.

The six scope entries are: institution verification (deferred), re-authentication
before erasure (U13, deferred to Group C), forum processing and incident
submission (out of scope), and real screen-reader and media testing and
cross-scope author permissions (partial).

Not tested: a real API, sign-in, data persistence, HTTP status codes, media or
mail. The Group A decisions and the Group C items remain open.

## Run the tests

From `src/ui`: `npm ci`, `npm run check`, `npm run build`, then
`npm run preview -- --host 127.0.0.1 --port 4399`. In another terminal,
install Playwright (`pip install playwright`), set `UI_BASE` to
`http://127.0.0.1:4399` and `CHROMIUM` to a Chromium executable, then run:

- `python scripts/learning-audit.py`
- `python scripts/learning-smoke-replay.py`
- `python scripts/combined-admin-audit.py`
- `python scripts/scenario-regression.py`

`scenario-regression.py` writes its results to `scenario-results/`, which
Git ignores. The tests use the prototype's stub data only.
