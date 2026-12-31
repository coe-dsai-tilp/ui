# Commons UI prototype

Screens on stub data, following [docs/conduct-ui.md](https://github.com/coe-dsai-tilp/commons/blob/develop/docs/conduct-ui.md)
in the commons repo, in the base theme (see Theme below).
SvelteKit and Tailwind, client-side only, no PWA. By default no page calls a
real API; live mode (below) connects some of them to the Core API.

```sh
npm install
npm run dev          # http://localhost:5173
npm run check        # type check
npm run build        # static output in build/
npm run smoke        # after a build: renders every route in headless Chromium
npm run types        # regenerate src/lib/api/schema.ts from commons src/API/api.json (or API_JSON=<path>)
```

Pick a persona in the header, or add `?as=<persona>` to a URL: `visitor`,
`learner`, `newuser`, `minor`, `suspended`, `author`, `moderator`, `org_admin`,
`platform_admin`, `privacy_officer`, `log_auditor`, `forum_moderator`.
State lives in memory and resets on reload.

## Live mode: the pages on the real API

`npm run dev:api` starts the same UI with `VITE_API_URL` from `.env.api`
(`http://localhost:8080/api/v1`). Then these pages call the Core API (the
`api` repo, branch `final-api`) instead of the stub store:

| Flow | Pages | API (docs/api.md) |
|---|---|---|
| Sign in | `/signin`, `/onboarding` | `GET /users/me`, `GET /users/me/permissions`, `POST /users/me/onboarding` |
| Courses | `/`, `/courses/[slug]` | `GET /courses`, `GET /courses/{course}`, `GET /courses/{course}/runs` |
| Enrolment | `/runs/[id]`, `/runs/[id]/enrol` | `GET /runs/{run}`, `GET /runs/{run}/items`, `POST /runs/{run}/enrolments` |
| My learning | `/me`, `/me/enrolments/[id]` | `GET /users/me/enrolments`, `/completed-courses`, `/withdrawals`, `GET /enrolments/{id}`, `GET`/`PUT .../progress`, `POST .../complete`, `POST .../withdraw` |
| Staff runs | `/staff/runs`, `/staff/runs/[id]` | `GET /runs`, `GET`/`PATCH /runs/{run}` (with `If-Match`), `POST /runs/{run}/submit`, `approve`, `reject`, `archive`, `suspend`, `restore` |
| Run revisions | `/staff/runs/[id]/revisions` | `GET /runs/{run}/revisions`, `GET /runs/{run}/schedule` (read only) |
| Notices | `/me/notices` | `GET /users/me/notices`, `POST /users/me/notices/{id}/read` |
| Profile | `/me/profile` | `GET /users/me`, `PATCH /users/me` (merge patch with `If-Match`): display name and accessibility needs |
| Role grants | `/staff/roles` | `GET /roles`, `GET /role-grants?scope_type=&scope_id=&active=&user=&cursor=` (a page at a time), `POST /users/search`, `POST /role-grants`, `POST /role-grants/{id}/end` |
| Platform settings | `/admin/settings` | `GET /settings`, `GET`/`PUT /settings/{key}` (with `If-Match`) |
| Audit log | `/admin/audit` | `GET /audit-events?action=` (newest first, a page at a time) |
| Lesson | `/runs/[id]/items/[item]` | `GET /runs/{run}`, `GET /runs/{run}/items`, `GET /users/me/enrolments`, `GET`/`PUT /enrolments/{id}/progress/{item_id}` |
| Privacy | `/me/privacy` | `GET`/`POST /users/me/consents`, `POST /users/me/erasure` |
| Users | `/admin/users` | `POST /users/search`, `GET /users/{id}`, `POST /users/{id}/suspend`, `/unsuspend`, `/identity-correction` |
| Courses | `/staff/courses` | `GET /orgs`, `GET`/`POST /orgs/{id}/courses`, `GET`/`PATCH /courses/{course}` (with `If-Match`), `POST /courses/{course}/runs` |
| Question banks | `/staff/question-banks` | `GET /courses/{course}/question-bank/versions`, `GET .../versions/{n}` (read only) |

Every other page stays on the stub store, and the menu in live mode shows only
the pages above. Courses, Question banks, Roles, Users, Settings and Audit log
appear in the menu only for holders of `course.create` or `course.update`,
`qb.write`, `role.read`, `user.read`, `setting.update` or `audit.read`; the API
still checks every request at its scope. Only the incidents page and
certificate verification stay off in live mode: the API has no endpoint for
them yet. Other npm scripts do not read `.env.api`, so the build, the
smoke test and the browser suites still run on the stub store.

Sign-in uses the API's development tokens; see "Environment and sign-in" below.

To run the API locally (from the `api` repo's README), with `pgdb` checked out
on `develop` beside `api`, PostgreSQL 16 or later and Go:

```sh
export DATABASE_URL="postgres://$USER@localhost:5432/commons_dev?sslmode=disable"
go run ./cmd/migrate up
APP_ENV=development go run ./cmd/migrate seed
APP_ENV=development DEV_AUTH=1 CORS_ORIGINS=http://localhost:5173 go run ./cmd/api
```

The demo data has four courses (one is a draft), five runs, and one user,
`priya`, the author of the draft run. Any other name makes a new user at first
sign-in, who then finishes on-boarding.

The sign-in is kept in `sessionStorage`, so it lasts across reloads but each
new tab signs in again. Run actions show only to holders of their permission
(`GET /users/me/permissions`); the run, course, org or platform grant must match the run. The API has the last word and its refusal is shown as it comes.

`scripts/live-check.py` drives these flows in a browser (33 checks) against a
freshly seeded API and `npm run dev:api`. `scripts/live-edge-check.py` adds the
edge cases (45 checks: refusals, a full run, a minor, 412, suspended users,
a 401 in mid-session, the connected screens, screens not connected) and needs a platform admin made by pgdb's bootstrap
script. Both change the demo data, so each runs on its own fresh seed; see
their docstrings. `scripts/wire-check.py` checks the screens connected later:
notices, profile, privacy, the lesson page, settings, the audit log, role
grants, users, courses and new runs, question banks and revisions (60 checks).
It needs the platform admin too, and makes new users each time, so it can run
again on the same database. `scripts/followup-check.py` (26 checks) covers the
Roles list with more than 400 grants (Load more, current or all grants, one
person by exact email or user id, one role) and the last review points of PR #7: a save
on Courses or Manage run that fails after the page was left is reported on the
next page, a save whose answer was lost is not called a conflict, and the
message is brought into view on a phone. It also covers the review of PR #11: a
Load more that fails (Roles, Audit) keeps the rows and offers Try again, the same
message said twice is brought into view twice, and a date typed in UTC that the
API gives back in IST counts as saved. It needs a fresh database with the
platform admin, and adds 450 users with `psql`, on the local database only.

In live mode, screens outside these flows say "Not connected in live mode"
instead of showing stub data. A request with no answer, body included, is
given up after 15 seconds ("API timed out"); a refused connection says "API not
reachable". A 401 on a request from the current login drops the token and
clears the session: the page shows its signed-out state and the header offers
"Sign in" again. The API lets browsers cache public reads for 60 seconds, so a visitor
can see a change up to a minute late; signed-in reads are not cached.

Known limits, from the API and the database, not the UI:

- Items have no titles yet, because no worker builds the revision manifest, so
  the item id is shown.
- Certificates are never issued: no worker exists.
- Creating a run needs `run.create` at the course; it is not connected yet.
- Uploading a new revision or a question bank version needs S3 (or MinIO) and
  the build workers; neither runs locally, so revisions and question banks are
  read only.
- A gated lesson is served by the content edge after a redirect with a signed
  ticket. A plain link cannot carry the sign-in token, so gated lessons do not
  open from the UI yet; public ones open at their public address.
- The audit log and role grants show other users by id: names need `user.read`.
- Messages to a minor's guardian are not built in the API.
- With the `rbac` migrations on (api `final-api` 2c7fa15, pgdb `develop`
  0a9ef22, rbac `develop` 3b0faad, API connecting as `commons_app`), every
  connected screen works, completing a course included: api#5 completes through
  pgdb's `complete_self()`, so "Mark complete" works and the course shows under
  Completed. One learner still cannot read another's enrolment (404).

## Environment and sign-in

| Variable | Where | Meaning |
|---|---|---|
| `VITE_API_URL` | `.env.api` | The Core API base, e.g. `http://localhost:8080/api/v1`. Set: live mode. Unset: stub mode. |
| `VITE_DEV_AUTH` | `.env.api` | `1` shows the development sign-in (`dev:<name>` tokens) on the dev server. |
| `VITE_DEV_AUTH_BUILD` | shell, at build time | `1` keeps the development sign-in in a built copy too (with `VITE_DEV_AUTH=1`). Off by default. Only for a demo deployment behind a password page: anyone who reaches it can sign in as any user, and the page says so in a banner. |
| `VITE_SEARCH_URL` | `.env.api` | The base under which the search service answers `POST /search`, e.g. `/api/v1`. Unset: the API base. |
| `VITE_SEARCH_MOCK` | `.env.api` | `1` answers the search page with sample results in the service's format; `0` asks the search service. |
| `SEARCH_TARGET` | shell | Where the dev server forwards `/api/v1/search`. Default `http://localhost:8090`, the search service's default. |

Development sign-in is for local demos (Vite dev server only; disabled in built assets unless `VITE_DEV_AUTH_BUILD=1` is set when building): the API accepts `dev:<name>` only with
`DEV_AUTH=1` and `APP_ENV=development`, and refuses it otherwise. Production
sign-in is OIDC: the API verifies provider tokens when `OIDC_ISSUER`,
`OIDC_AUDIENCE` and `OIDC_JWKS_URL` are set, but the UI has no OIDC login yet.
That needs the provider's issuer, a client id and a registered redirect URI,
which the project does not have yet. With live mode on and `VITE_DEV_AUTH` unset, or in a built app, the sign-in page says so instead of offering dev sign-in.

A demo build with development sign-in, for a deployment behind a password page:

```sh
VITE_API_URL=https://<host>/api/v1 VITE_DEV_AUTH_BUILD=1 VITE_SEARCH_MOCK=0 npx vite build --mode api
```

The API there must also run with `DEV_AUTH=1` and `APP_ENV=development`, or it
refuses the `dev:<name>` tokens. `VITE_SEARCH_MOCK=0` makes the search page ask the
search service; without it the build shows the sample results of `.env.api`.

Stub mode: `npm run dev` (personas in the header). Live mode: start the API,
then `npm run dev:api` and open http://localhost:5173.

Live reads disregard results from old accounts, routes and filters. Safeguards:
- A consecutive unresolved identical POST reuses its idempotency key within the current login, if retried; an intervening write starts a new intent; a definitive response ends the attempt. Only endpoints which honour that header support replay. No automatic POST retries are made.
- A missing ETag prevents staff saves. Stale ETag refusals still reload the latest record.
- Pagination stops with an explicit error rather than silently presenting partial results.
- The progress UI disables unavailable items using the outline read decision. The live-edge suite independently checks the API refusal.

For focused UI-only verification, start the Vite dev server in API mode and run `python scripts/ui-hardening-check.py`. It simulates the API in the browser to exercise races, retries, pagination, staff permissions, ETags and learning controls. It does not run real DB tests.

## Lesson search

`/search` (header: "Search lessons") asks the search service (search repo,
`docs/api.md`) with `POST /api/v1/search` and `{"filter": {"q": ...}, "limit": 10}`.
A signed-in user sends the same bearer token as to the API; a visitor sends none,
so each person finds only the lessons they may open. Results show the course, the
run, the lesson, its kind and each matching place (pages, slide, sheet range, or a
time in a video) with its snippet as plain text. "Open lesson" (the lesson page)
and "Open" (the run) appear only when `read.allowed` is true. A signed-in user can
pick one of their runs under "Search in", which sends `filter.run` with the run's
short form; without it the body has no `run`. On any error nothing is shown; `core-unavailable`
in particular shows no results at all.

The search service sends no CORS headers, so in development the Vite dev server
forwards `/api/v1/search` to it (`vite.config.js`). In a deployment the proxy in
front must send that path to the service, as its README says.

`.env.api` starts with `VITE_SEARCH_MOCK=1`: sample results, marked as such on the
page, so the page works without the service. To use the service, run it (default
port 8090) and start the UI with `VITE_SEARCH_MOCK=0 npm run dev:api`.

`python3 scripts/search-check.py` checks the page in the browser with a simulated
API. With `VITE_SEARCH_MOCK=1` it checks the sample results; with
`SEARCH_TARGET=http://localhost:8099 VITE_SEARCH_MOCK=0 npm run dev:api` it starts
a stand-in service on port 8099 and checks the request, the results and every
error type of `docs/api.md`. It does not run the real search service.

## Running the tests

```sh
npm ci
npm run check                     # svelte-check: types and Svelte warnings
npm run build
npm run smoke                     # 60 page checks on the build; CHROMIUM=<path> if `chromium` is not on PATH
sh scripts/run-browser-tests.sh   # builds, starts a preview, runs the five stub-mode suites
```

The browser suites and the live scripts need Python 3 with Playwright
(`pip install playwright`, then `python3 -m playwright install chromium`, or
set `CHROMIUM` to an installed Chrome or Chromium). For the live scripts, start
the API as above on a fresh seed, run `npm run dev:api`, then
`python3 scripts/live-check.py`; reseed, make the platform admin, and run
`python3 scripts/live-edge-check.py` and `python3 scripts/wire-check.py`; on
another fresh database with the platform admin, `python3 scripts/followup-check.py`.

## Scenarios to screens

| Scenario | Screens |
|---|---|
| 01 Self-enrol | `/`, `/courses/[slug]`, `/runs/[id]`, `/runs/[id]/enrol`, `/me` |
| 02 On-boarding | `/signin`, `/onboarding` (display name step), `/me/profile`, `/admin/users` |
| 03 Minor | `/onboarding` (guardian email), `/runs/[id]/enrol` as `minor` (allowed, guardian told) |
| 04, 04a Publish a run | `/staff/courses`, `/staff/runs`, `/staff/runs/[id]`, `/staff/runs/[id]/revisions` |
| 05 Certificate | `/runs/[id]/items/[item]`, `/me/enrolments/[id]`, `/verify` (future) |
| 06 HEI verification (future) | `/me/profile` |
| 07 Forum report and grievance | Links out to the forum service: Discussion on `/runs/[id]`, Report a problem on `/runs/[id]/items/[item]`, Grievance in the header and footer |
| 08 Withdraw and erase | `/me/privacy` |
| 09 Breach | `/admin/incidents`, `/admin/audit`, `/me/notices` |
| 10 Screen reader | `/runs/[id]`, `/runs/[id]/items/[item]`, `/me/profile` |
| 11 Anonymous reader | `/`, `/courses/[slug]`, `/runs/run-t1` |
| 12 Take down | `/staff/runs`, `/staff/runs/[id]`, `/me/notices`, `/admin/audit` |
| 13 Auditor to learner | `/runs/[id]/enrol`, `/me`, `/staff/roles` |
| 14 Three timelines | `/courses/data-literacy`, `/staff/runs`, `/staff/roles`, `/staff/question-banks` |

## Layout

- `src/routes/`: one folder per screen. Screen-only stub data is in its `stub.ts`.
- `src/lib/components/`: shared pieces, one per file.
- `src/lib/stub/`: shared entities and the in-memory stand-in for the API.
- `src/lib/api/schema.ts`: types generated from `api.json`.

## Theme

One theme for every screen: a neutral base, with Thapar red only as an accent
(logo, main button, links, active tab). Learner and moderator screens are
mobile first; creator screens are desktop first.

- `src/app.css`: the colours, font (Inter) and radii, as Tailwind theme names:
  `brand`, `brand-dark`, `brand-soft`, `ink`, `muted`, `page`, `card`, `line`,
  `field`, `ok`, `warn`, `quiet-soft`. Use these names (`bg-brand`,
  `text-muted`, `border-line`), never raw colours or `gray-*`.
- `src/lib/components/`: build screens from these. `Button` takes
  `variant="primary"` for the one main action of a screen. `Box` is a card.
  `Badge` shows a status (`ok`, `warn`, `quiet`, `alert`). `Chip` is a filter.
  `TabBar` is the phone tab bar; `Brand` is the logo in the header.
- Touch targets are at least 44px tall (`min-h-11`).
- `static/ti-mark.png`: the logo mark, until the official file is in.

The stub copies a few server rules (read access, enrolment, run states) so the
screens behave. The API is the authority for all of them.

## Forum links

The forum is a separate service ([docs/forum/ui.md](https://github.com/coe-dsai-tilp/commons/blob/develop/docs/forum/ui.md) in the commons repo).
This app only links to it, at `FORUM` in `src/lib/stub/data.ts` _(assumed)_:
`/runs/{run}/discussions`, `/report-problem?run={run}&item={item}`,
`/grievances/new`, `/queue` (the work queue, for forum moderators) and
`/threads/{ref}` (the staff note thread a rejection notice links to).

## Fields not yet in api.json

`src/lib/api/pending.ts` holds the fields decided in `docs/` that `api.json`
does not carry yet: `display_name`, `guardian_email`, the `certified`
enrolment state, the `forum` Notice kind and `link`, and date history. Remove
each when `api.json` is regenerated.
