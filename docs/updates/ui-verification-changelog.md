# UI verification changelog

## 2026-12-23: remaining fixes from the claims audit

- Fixed K3 to K8 of [the claims audit](../audit/audit-log-20261223T042702.md) and its four "seen in passing" items. Impossible dates are refused (K3). Completed and certified learners get the paused and restored notices (K4). The email search on the roles screen is audited as `user.read`, and the sync checklist line on legal names is corrected (K5). The scenario 12 notice step waits for the page and needs one new notice, and the scenario script exits with 1 on a failure (K6, K7). The `src/ui` README lists all five forum links (K8). See [final verification](ui-final-verification.md).
- Added `src/ui/scripts/click-audit.py`, the 69 click-through checks that were reported on 2026-12-22 but were not in the repo. F02, S03 and S04 now point to it.
- Also fixed: the browser asked for a missing `/favicon.ico` (a 404 in the console), and the docstring of `combined-admin-audit.py` named the wrong findings.
- Check and build pass. Smoke 60/60, learning audit 47/47, smoke replay 60/60, admin audit 65/65, click audit 69/69, scenario suite 61 pass, 0 fail, 6 scope entries.
- Corrections to earlier entries: the 2026-12-19 prototype push was committed on 2026-12-20 (`c037d7b`). The 2026-12-20 counts (54 passed, 8 failed) and the native smoke timeout come from a test harness and an environment that are not in this repo, so they cannot be rerun from it. The same 67 entries are now covered by `scenario-regression.py`.

## 2026-12-23: fixes from the claims audit

- Fixed K1 and K2 of [the claims audit](../audit/audit-log-20261223T042702.md). An admin `learner` grant now needs an active, on-boarded user _(assumed reading of api.md flow 4)_. A schedule save now needs a current revision.
- Check and build pass. Smoke 60/60, learning audit 47/47, smoke replay 60/60, admin audit 52/52. The scenario suite gives 60 passes, 6 scope entries and the one known failure (K6).

## 2026-12-22 — follow-up fixes

- Corrected oversized capacity validation (U18), revocation of completed learner grants and draft admin enrolment (U19/U2), and restricted staff route title visibility (U4).
- Added reproducible admin and scenario regression scripts and [final verification evidence](ui-final-verification.md). Corrected build passed typecheck, 47/47 learning, 59/59 smoke replay, and 48/48 admin checks.

## 2026-12-22

- Fixed all 17 Group B findings of the UI audit (`archive/docs/ui-audit-log.md`) and U45 in `src/ui`. See [the Group B fixes](ui-audit-group-b-fixes.md).
- These fixes cover F01, F02, F04 to F08 and S01 to S04 of [the verification report](ui-verification-report.md). F03 (re-authentication, U13 in Group C) is still open.
- Added `src/ui/scripts/learning-audit.py` (47 checks) and `src/ui/scripts/learning-smoke-replay.py`. `npm run smoke` now has 59 checks, including checks that text is absent.
- Check, build and smoke (59/59) pass, as do both Python scripts (47/47 and 59/59).
- Corrected the claim in [the sync checklist](UI%20Sync%20Checklist.md) that `/admin/incidents` was in sync (UI audit U12).

## 2026-12-20

- Reviewed the supplied iteration-2 grey-box prototype against the Commons requirements snapshot at commit `8ee6ee84868210c93612607df6c5764a366bedd9`.
- Derived 67 verification entries across the 14 numbered core scenarios.
- Ran and repeated 62 browser assertions: 54 passed, 8 failed. Five other entries are scope assessments (two partial, one deferred, two out of scope).
- Reproduced the eight original failed checks. Found four additional discrepancies during targeted checks.
- Documented requirement references, observed behaviour, frontend causes, suggested corrections and acceptance criteria in [the verification report](ui-verification-report.md).
- Recorded remaining work in [status and TODO](ui-verification-status-todo.md).

No application source, API, database or real authentication changes are included in this update. This is a documentation and verification contribution.


## 2026-12-19

- Synced the grey-box prototype with the commons docs and HANDOVER.md: forum links (mock forum and reports removed), display names, minors with guardian email, erasure without cancel, Current/Completed/Certified/Withdrawn lists, rejection reason and notice, date history, failed jobs, courses with no current run, suspended user. See [the sync checklist](UI%20Sync%20Checklist.md).
- Pushed the prototype to src/ui. Type check, build and smoke tests (41/41) passed where the sync was made. In the 2026-12-20 review the native smoke command timed out, so those 41 checks were replayed separately there (see the verification report).
