# Handover

For the next person. Read [src/ui/README.md](src/ui/README.md) first: it has how to
run the UI, both modes, the environment variables and the checks.

## Where it stands

Every screen of the scenarios is built as a grey-box prototype on stub data. In live
mode, sign-in, the catalogue, enrolling, My learning (with completing a course), the
staff run pages and the lesson search page work on the real API. The whole flow ran
on one computer with Core, `rbac` on, and the search service. It has not run on AWS.

There is no styling yet beyond plain Tailwind boxes. The OIDC sign-in is not in the
UI: live mode signs in with the API's development tokens.

## Rules (keep them)

- Use git flow. Work on `feature/<name>`, and open a pull request into `develop`.
  Someone else reviews it.
- `commons` is the authority on the design (`docs/api.md`, the scenarios,
  `docs/conduct-ui.md`). The UI follows it; a change of behaviour goes there first.
- The API decides every rule. The UI may hide a button the caller cannot use, but
  it never decides access itself, and it shows the API's refusal as it comes.
- A screen not connected to the API says "Not connected in live mode". It never
  shows stub data as if it were real.
- Never ship a build with `VITE_DEV_AUTH_BUILD=1` without a password page in front:
  anyone could sign in as anyone.
- Run `npm run check`, `npm run smoke` and the browser suites before a pull request,
  and the live scripts when a change touches live mode.

## Pending

- Connect the other screens: the lesson page, notices, profile, privacy, users, role
  grants, courses, question banks, revisions, settings and the audit log. Their API
  endpoints exist.
- Incidents and certificate verification: the API has no endpoint for them yet.
- Uploading a revision or a question bank needs S3 and the build workers.
- Opening a gated lesson goes through the content edge, which the UI does not reach.
- The OIDC sign-in, to replace the development tokens.
- The forum has its own UI (`docs/forum/ui.md` in `commons`); the platform UI only
  links to it.
- A design pass, using the approved dashboard designs.

## Open decisions

1. Where the built UI is hosted on AWS, and whether it is behind a password page for
   the demo.
2. Who styles the screens, and when, against which designs.

## On a server

- Build with `VITE_API_URL=https://<host>/api/v1 VITE_DEV_AUTH_BUILD=1
  VITE_SEARCH_MOCK=0 npx vite build --mode api` in `src/ui`, and serve `build/` as a
  static site. Leave out `VITE_DEV_AUTH_BUILD=1` once OIDC is in.
- The API must allow the UI's address in `CORS_ORIGINS`.
- Send `/api/v1/search` to the search service, on the same host as the API: the
  service sends no CORS headers.

## First steps

1. `git pull` on `develop`, then `cd src/ui && npm ci`.
2. `npm run dev` for stub data, or `npm run dev:api` with the API running (see the
   README).
3. `npm run check && npm run build && npm run smoke`.
