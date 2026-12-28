# Forum UI

The forum's own app, as `docs/forum/ui.md` in `commons` designs it. It uses the same
stack and design as the platform UI (`src/ui`): SvelteKit, Svelte 5, Tailwind CSS v4,
and the same theme and components.

It runs in two modes:

| Command | Mode | Data |
|---------|------|------|
| `npm run dev` | Stub | Stub data in the browser, with a persona picker. Nothing is sent anywhere |
| `npm run dev:api` | Live | The forum service (`api` repo, branch `forums`) and the Core API |

Both modes run on http://localhost:5174. The platform UI stays on 5173.

## Screens

These follow `ui.md`, Screens.

| Route | Screen | Who |
|-------|--------|-----|
| `/` | Your Runs and the latest discussions | Signed in |
| `/runs/{run}/discussions` | The discussions of a Run, a search, and "New discussion" if `me/capabilities` allows it | The Run's learners and staff |
| `/threads/{ref}` | A thread of any type: status and due dates in words, the opening post, the replies, the reply box, "Report this post", Edit and Withdraw | Whoever sees it |
| same, handler panel | Assign to me, change the status (a resolution is needed to resolve or dismiss), internal replies, history | Handlers |
| `/report-problem?run=&item=` | Content problem form, with the Run and lesson from the link | Signed in |
| `/grievances/new` | Private complaint, with who sees it and when to expect an answer | Signed in |
| `/me` | My threads, by type | Signed in |
| `/queue` | Work queue. Tabs: post reports, content reports, grievances (only the ones the caller handles). Filters: assigned to me, unassigned, overdue. Overdue first | Handlers |
| `/notes` | Internal notes, a filter, and "New note" | Note readers and writers |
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
| `meera` | Forum moderator |
| `priya` | Author of `b71-001`: handles its content reports |
| `vikram` | Course moderator |
| `gopal` | Grievance Officer |
| `admin` | Platform admin: reads notes |
| `visitor` | Not signed in |

The stub applies the visibility rules of `data-model.md` itself. It has an overdue
grievance, a hidden reply, an internal reply, a resolved report and a note.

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
- The forum service started with:
  - `CORE_URL`
  - `FORUM_SERVICE_TOKEN` (the same token)
  - `DEV_AUTH=1`
  - `FORUM_ADDR=:8092`, because 8090 is the search service's port
  - `CORS_ORIGINS=http://localhost:5174`

See `forum/README.md` on the `forums` branch.

The UI asks Core for who is signed in (`/users/me`), the caller's enrolments and Run
names, and run-scoped `run.write` grants. With the grants it finds the Runs whose
content reports an author handles.

## Which database and API (28 Dec)

- The forum's database is now in `pgdb` (`src/forum`, merged to `develop`). The UI uses
  its names for the types ("Report on a post", "Content problem report", "Internal
  note") and its rules: discussions and internal notes have no assignee.
- The HTTP API on `api` (branches `forums` and `feature/forum-worker`) still runs on its
  own draft migrations. Its README says it cannot run on pgdb's forum database until
  the API is adapted. So live mode was tested against that API on its draft database,
  built from `feature/forum-worker`. When the API moves to pgdb's database, live mode
  should be checked once more.

## Where the service differs from `api.md`

The screens follow `commons`. The live client (`src/lib/forum/live.ts`) adapts these
differences, and they are worth raising with the forum team:

1. Threads and replies come flat: `author_id` and `author_name`, `run_id`, `assignee_id`
   and `assignee_name`. `api.md` uses `author: {id, display_name}`, `run: {id, short, name}`
   and `assignee`.
2. There is no `can` on a thread, and no `reply_count`. The UI works out `can` from
   `GET /me/capabilities` for the buttons only. The service still decides.
3. `GET /threads?run=` takes only a UUID. `api.md` also allows `ccc-rrr`. The UI looks up
   the UUID in Core.
4. `GET /threads` has no `mine`, `assigned_to_me` or `overdue` filters. The queue and
   My threads filter in the browser.
5. `GET /me/capabilities` without `?run=` does not include a Run author's content
   reports.
6. A post report has no `target.excerpt`, so the reported post is not quoted.
7. A reply's ETag comes only when one writes it. To hide or remove a reply, the UI
   sends `If-Match: *`.
8. Events give the assignee as a user id, not a name.

## Not done

- Attachments: the service has them; the UI does not upload yet.
- Inviting participants: it needs a user lookup.
- The audience form of a note: `ui.md` says it is not designed. It is plain text for now.

## Checks

- `npm run check` and `npm run build`.
- `python3 scripts/stub-check.py` runs with `npm run dev`.
- `python3 scripts/live-check.py` runs with `npm run dev:api` against a fresh forum
  database. It creates threads.

## Demo people in live mode

The API's demo data has only `priya`. On a local throwaway database, after
`migrate seed`, run `psql "$DATABASE_URL" -f scripts/forum-people.sql`. Then enrol the
two learners in Python, Winter 2026:

```sh
for u in asha ravi; do
  curl -X POST -H "Authorization: Bearer dev:$u" \
    http://localhost:8080/api/v1/runs/d0000000-0000-4000-8000-000000000003/enrolments
done
```
