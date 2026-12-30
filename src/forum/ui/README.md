# Forum UI

The forum's own app, as `docs/forum/ui.md` in `commons` designs it. It uses the same
stack and design as the platform UI (`src/ui`): SvelteKit, Svelte 5, Tailwind CSS v4,
and the same theme and components.

It runs in two modes:

| Command | Mode | Data |
|---------|------|------|
| `npm run dev` | Stub | Stub data in the browser, with a persona picker. Nothing is sent anywhere |
| `npm run dev:api` | Live | The forum service (`api` repo, `final-api`, on pgdb's forum database) and the Core API |

Both modes run on http://localhost:5174. The platform UI stays on 5173.

## Screens

These follow `ui.md`, Screens.

| Route | Screen | Who |
|-------|--------|-----|
| `/` | Your Runs and the latest discussions | Signed in |
| `/runs/{run}/discussions` | The discussions of a Run, a search, and "New discussion" if `me/capabilities` allows it | The Run's learners and staff |
| `/threads/{ref}` | A thread of any type: status and due dates in words, the opening post, the replies, the reply box, "Report this post" (with a reason), Edit and Withdraw, and Edit on one's own reply while the service allows it | Whoever sees it |
| same, handler panel | Assign to me, change the status (a resolution is needed to resolve or dismiss), hide, show or remove a reply, internal replies, history with names | Handlers |
| same, a report on a post | The reported post and who wrote it, and "Record an infraction" against the writer | Its moderators; `infraction.record` holders |
| same, an appeal | The infraction it appeals, and "Overturn the infraction" (asks to confirm) | The appeal's handler, never who recorded it |
| `/report-problem?run=&item=` | Content problem form, with the Run and lesson from the link | Signed in |
| `/grievances/new` | Private complaint, with who sees it and when to expect an answer. `?infraction=<id>` makes it an appeal of that warning | Signed in, also when suspended |
| `/me` | My threads, by type, and "Warnings on your account" with "Appeal this warning" | Signed in |
| `/queue` | Work queue. Tabs: post reports, content reports, grievances (only the ones the caller handles). Filters: assigned to me, unassigned, overdue. Overdue first | Handlers |
| `/notes` | Internal notes, a filter, and "New note": its Run, what it is about, its readers (picked from the Run, by email, or by user id), title and text | Note readers and writers |
| `/infractions` | Warnings on record, active or overturned, with a link to the report | `infraction.record` holders |
| `/signin` | Development sign-in (live mode only) | Everyone |

Phones get a bottom tab bar (Discussions, My threads, Queue), because learners and
moderators come first on mobile. Status, due dates and "internal" are always written
as text, not shown by colour alone.

## Stub mode

`npm run dev`. The grey bar picks a persona, or use `?as=<name>` in the URL. The
personas are the people of `migrations.md`:

| Persona | Who |
|---------|-----|
| `asha`, `ravi` | Learners of Python for Everyone, Winter 2026 (`b71-001`) |
| `kiran` | Learner of another Run (`a3f-0b2`) |
| `meera` | Forum moderator: also records infractions |
| `priya` | Author of `b71-001`: handles its content reports |
| `dev` | Second author of `b71-001`: a note's reader |
| `vikram` | Course moderator |
| `gopal` | Grievance Officer |
| `admin` | Platform admin: reads notes, records infractions, finds people by email |
| `visitor` | Not signed in |

The stub applies the visibility rules of `data-model.md` and pgdb's forum database
itself. It has an overdue grievance, a hidden reply, an internal reply, a resolved
report, a note with two readers and an active infraction against `kiran`.

## Live mode

`npm run dev:api` reads `.env.api`:

| Variable | Default |
|----------|---------|
| `VITE_FORUM_API_URL` | `http://localhost:8092/forum/api/v1` |
| `VITE_CORE_API_URL` | `http://localhost:8080/api/v1` |
| `VITE_DEV_AUTH` | `1`: the `dev:<name>` tokens. Never in a deployment |
| `VITE_PLATFORM_URL` | `http://localhost:5173`, for links back to Runs and lessons |

The forum service needs:

- Core running with `SERVICE_TOKENS=forum=<a token of 32 or more characters>`.
- Core's `CORS_ORIGINS` including `http://localhost:5174`.
- The forum database made by `forum-migrate` from `pgdb/src/forum/migrations`, and
  the service connected as `forum_app` (so the row rules apply), not as the owner.
- The forum service started with:
  - `CORE_URL`
  - `FORUM_SERVICE_TOKEN` (the same token)
  - `DEV_AUTH=1`
  - `FORUM_ADDR=:8092`, because 8090 is the search service's port
  - `CORS_ORIGINS=http://localhost:5174`

See `forum/README.md` on `final-api` in the `api` repo.

The UI asks Core for who is signed in (`/users/me`), the caller's enrolments and Run
names, and run-scoped `run.write` grants. With the grants it finds the Runs whose
content reports an author handles.

## Which database and API (29 Dec)

Live mode was tested against `final-api` at `c2c1aca` (it has `forums` at `428b9fe`),
with Core on pgdb `develop` and rbac `develop`, and the forum on pgdb's forum database
(`src/forum`), as `forum_app`.

The service now sends what `api.md` asks for, and the UI uses it:

- `can` on every thread, and per reply (`edit`, `moderate`).
- An ETag per reply. Hide, show, remove and edit send it as `If-Match`.
- A change to a thread sends the version the page last read, so a decision made on a
  stale page gets 412 and the page loads again. It does not read the thread again
  first.
- Names for the user ids in the history (`names`).
- `reported_post`, for a report's handlers.
- `?run=` takes a short form, and `?mine=true` lists one's own threads. A suspended
  user may list nothing else.
- Infractions: record, list, read, overturn.
- A note's `audience`: 1 to 50 user ids.
- Core's note to a Run's authors when the Run is rejected (`c2c1aca`). It shows like any
  other note, "About this Run". Core sends it only when it runs with `FORUM_URL` and
  `FORUM_CALLBACK_TOKEN` (the forum's callback token).

## Where the service still differs, or falls short

Worth raising with the forum team:

1. A note's readers come as user ids only. An author often may not ask Core for
   their names (`/users/lookup` answers only for people the caller may see), so the
   UI shows "User 0000a6" for those. Names with `audience`, as with `author_name`,
   would fix it.
2. `reported_post` has `author_id` but no `author_name`. For a reported thread the UI
   reads the thread for the name; for a reported reply it cannot, and shows the id.
3. The warnings on a new note ("holds no staff permission at this run") never come.
   The service asks Core's `/internal/permission-holders` for `note.create`,
   `note.read`, `post.moderate` and `infraction.record`, and Core answers 422 ("The
   holders of this permission cannot be listed"), so it skips all warnings. The UI
   shows them when they come (stub mode has them).
4. Threads and replies come flat (`author_id` and `author_name`, `run_id`,
   `assignee_id`), not as `api.md`'s `author`, `run` and `assignee`. The live client
   turns them into the design's shapes.
5. `GET /me/capabilities` without `?run=` does not include run-scoped roles, so the
   UI also asks each Run where the caller holds a role, and merges the answers.

## Files and invited people

- Files: an optional file on Report a problem, the grievance form, the reply box and
  (for the author) the opening post. PNG, JPEG, WebP, PDF or text, up to 10 MB,
  checked in the page and again by the service. The page asks the service for an
  upload link (`POST /threads/{id}/attachments`), sends the file there, and lists
  the files with their check status: "Being checked", "Blocked", or Download.
  The thread or reply is sent first; if its file fails, the page says so.
- The service needs file storage (`FORUM_S3_*`). The storage must allow PUT and GET
  from the forum UI's origin (CORS). There is no virus scanner yet, so files stay
  "Being checked" until one marks them clean.
- Invited people: in the handler panel of reports and grievances (not discussions or
  notes), at most 10, through `PUT /threads/{id}/participants`. The service sends
  invited people as ids only; names come from Core, the history or their replies.
- The platform UI links here when its `.env.api` sets `VITE_FORUM_UI_URL`.

## Checks

- `npm run check` and `npm run build`.
- With `npm run dev`: `python3 scripts/stub-check.py`, `stub-check-2.py` and `stub-check-3.py`.
- With `npm run dev:api`, on a fresh forum database (they create threads):
  `python3 scripts/live-check.py`, then on another fresh one
  `python3 scripts/live-check-2.py` and `python3 scripts/live-check-3.py`.
  The last needs the platform admin `dev|boss` (pgdb's `platform_admin.sql`), and Core
  started with `FORUM_URL` and `FORUM_CALLBACK_TOKEN` for the rejection note. It
  suspends and unsuspends Ravi.
- `python3 scripts/live-check-4.py` (files and invited people), on a fresh database with
  the forum service given file storage. It marks files clean or blocked with `psql`
  (`FORUM_DB_URL`), as a scanner would.
- `python3 scripts/live-check-5.py`, with the forum service run without file storage.
- `python3 scripts/live-check-6.py`, on a fresh database with file storage: a stale page
  while a file is checked (two Grievance Officers), a reply when the connection drops or
  its answer is lost, a quick switch of queue tabs, and a thread of 520 replies. It gives
  Meera and Gopal one more role and adds the replies with `psql`, on the local database
  only.

## Demo people in live mode

The API's demo data has only `priya`. The script adds asha, ravi, meera, gopal and
nisha (a second author of Python, Winter 2026). On a local throwaway database, after
`migrate seed`, run `psql "$DATABASE_URL" -f scripts/forum-people.sql`. Then enrol the
two learners in Python, Winter 2026:

```sh
for u in asha ravi; do
  curl -X POST -H "Authorization: Bearer dev:$u" \
    http://localhost:8080/api/v1/runs/d0000000-0000-4000-8000-000000000003/enrolments
done
```
