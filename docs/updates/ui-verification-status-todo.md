# UI verification status and TODO

## Status

- [x] Review the supplied Commons documentation and iteration-2 UI prototype.
- [x] Derive the 67-entry scenario verification matrix.
- [x] Execute and rerun the 62 applicable browser assertions.
- [x] Document 54 passing and 8 failing assertions and five scope assessments.
- [x] Investigate failures and record four additional findings.
- [x] Prepare a correction proposal with requirement references and acceptance criteria.

See [verification report](ui-verification-report.md) for details, scope limits and findings F01-F08 and S01-S04.

## TODO

Updated 2026-12-23, after the claims audit fixes ([final verification](ui-final-verification.md)).

- [x] Agree the shared UI source baseline with the team. The fixes start from ui `develop` at e49fad7.
- [ ] Clarify re-authentication (F03). This is U13 in Group C of the UI audit. The forward-only progress rule (S01) is applied, following UI audit U15.
- [x] Reject enrolment in unavailable drafts and guard suspended Run content and progress (F04, F05; UI audit U2, U1).
- [x] Keep enrolment, scoped role grant and audit lifecycle consistent (F06-F08; UI audit U3).
- [x] Synchronise progress summaries and isolate progress by enrolment (F01, S02); progress moves forward only (S01; UI audit U15).
- [x] Preserve per-user consent history (F02; UI audit U14).
- [ ] Implement the agreed simulated re-authentication flow (F03).
- [x] Correct first draft revision build and retain independent Run revision histories during navigation (S03, S04; UI audit U41).
- [x] Retest each corrected issue and run typecheck/build/smoke. See the testing section of the Group B fixes.
- [x] Re-evaluate the original 67 entries together; 61 pass, 0 fail, 6 scope entries including deferred U13. See [final verification](ui-final-verification.md).
- [x] Fix K1 to K8 and the "seen in passing" items of the [claims audit](../audit/audit-log-20261223T042702.md).
- [x] Put the 69 click-through checks in the repo (`src/ui/scripts/click-audit.py`).
- [ ] Separate human review and final retest after pulling the latest develop.
- [ ] Group A decisions (U8, U9, U20, U27) and Group C items of the UI audit.
- [ ] Verify the changes on develop after merging. Do not push directly to master.

## Scope

The initial review is complete. The fixes for every finding except F03 were made and tested on 2026-12-22. The assessment covers client-only mock behaviour, not real service delivery, authentication, database or CDN operations.
