"""Live mode: issue #9 (Roles with more than 400 grants) and the four points left
from the last review of PR #7. Needs Core (final-api) with a fresh database and
the bootstrap platform admin dev|boss, and this UI with `npm run dev:api` (5173).
It adds 450 users with a platform grant with psql, on the local database only.
Exits 1 when a check fails.

1. Roles: the list comes a page at a time with Load more, shows current grants
   or all, and one person's grants by exact email or user id.
2. Courses: a save, Create run or Create course that fails after the page was
   left is reported on the next page.
3. Manage run: a 412 whose reload ends after the page was left gives a message
   that makes sense on the next page, and none after a sign-out.
4. Manage run: after a save whose answer was lost, saving again says it is
   saved already, not "you typed 20, now 20".
5. On a phone, the message after Save (a refusal at the bottom) is in view,
   also when the same refusal comes a second time.
Review of PR #11:
6. A Load more that fails (Roles, Audit) keeps the rows and offers Try again.
7. A date typed in UTC (…Z), given back by the API in IST, counts as saved.
"""
import json, os, re, subprocess, sys, uuid, urllib.request, urllib.error
from playwright.sync_api import sync_playwright, expect

B = os.getenv("UI_BASE", "http://localhost:5173"); API = os.getenv("CORE_API", "http://localhost:8080/api/v1")
ORG = "0e000000-0000-4000-8000-000000000002"; DRAFT = "d0000000-0000-4000-8000-000000000005"
PSQL = ["psql", "-q", "-h", os.getenv("PGHOST", "/tmp"), "-U", "postgres", "-d", os.getenv("CORE_DB", "commons_dev"), "-At", "-c"]
ok = 0; bad = []
def check(name, fn):
    global ok
    try: fn(); ok += 1; print("ok  ", name)
    except Exception as e: bad.append(name); print("FAIL", name, str(e).splitlines()[0][:180])
def api(m, p, who="boss", body=None, match=None):
    h = {"Authorization": f"Bearer dev:{who}"}
    if body is not None: h["Content-Type"] = "application/merge-patch+json" if m == "PATCH" else "application/json"
    if m == "POST": h["Idempotency-Key"] = str(uuid.uuid4())
    if match: h["If-Match"] = match
    r = urllib.request.Request(API + p, method=m, headers=h, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(r) as x: return json.loads(x.read() or b"null"), x.headers.get("ETag")
def sql(q): return subprocess.run(PSQL + [q], check=True, capture_output=True, text=True).stdout.strip()
# window.__slow rules: {m, u, d, after, fail, lose}.
#   after: send now, hold the answer d ms. fail: no request; after d ms answer 500.
#   lose: send it, then the answer is lost (once).
SLOW = """(() => { const f = window.fetch; window.fetch = async (...a) => {
  const u = String(a[0] && a[0].url || a[0]); const m = ((a[1] && a[1].method) || (a[0] && a[0].method) || 'GET').toUpperCase();
  const rule = (window.__slow || []).find(r => r.m === m && new RegExp(r.u).test(u));
  if (!rule) return f(...a);
  if (rule.fail) { await new Promise(r => setTimeout(r, rule.d)); return new Response(JSON.stringify({type: 'https://commons.example/problems/internal', title: 'Internal error', status: 500}), {status: 500, headers: {'Content-Type': 'application/problem+json'}}); }
  if (rule.lose) { await f(...a); window.__slow = window.__slow.filter(r => r !== rule); throw new TypeError('Failed to fetch'); }
  if (rule.after) { const res = await f(...a); await new Promise(r => setTimeout(r, rule.d)); return res; }
  await new Promise(r => setTimeout(r, rule.d)); return f(...a); }; })()"""

ON = {"date_of_birth": "1985-01-01", "consents": [{"purpose": "platform_use", "action": "grant", "notice_version": "https://github.com/coe-dsai-tilp/commons/blob/demo/notices/platform.md", "notice_sha256": "1f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a7988"}]}
api("GET", "/users/me")
try: api("POST", "/users/me/onboarding", "boss", ON)
except urllib.error.HTTPError as e:
    if e.code != 409: raise
who = "fu" + uuid.uuid4().hex[:6]
api("GET", "/users/me", who); api("POST", "/users/me/onboarding", who, ON)
mid = api("GET", "/users/me", who)[0]["id"]
api("POST", "/role-grants", body={"user": mid, "roles": ["org_admin"], "scope": {"type": "org", "id": ORG}})
COURSE = "Follow-up Course " + uuid.uuid4().hex[:6]
ORG_NAME = api("GET", f"/orgs/{ORG}", who)[0]["name"]
api("POST", f"/orgs/{ORG}/courses", who, {"slug": "fu-" + uuid.uuid4().hex[:6], "title": COURSE, "summary": "For the checks"})

# 450 users with a current platform grant, and one more whose grant has ended.
sql("""INSERT INTO app_user (id, oidc_subject, legal_name, display_name, date_of_birth, email, onboarding_ends_at, onboarding_finished_at)
 SELECT ('f0000000-0000-4000-8000-' || lpad(to_hex(i), 12, '0'))::uuid, 'dev|many' || i, 'Many ' || i, 'Many ' || i, '1990-01-01', 'many' || i || '@example.ac.in', now() + interval '7 days', now()
 FROM generate_series(1, 451) i ON CONFLICT DO NOTHING""")
sql("""INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by, valid_from, valid_to)
 SELECT gen_random_uuid(), ('f0000000-0000-4000-8000-' || lpad(to_hex(i), 12, '0'))::uuid, (SELECT id FROM role WHERE name = 'repo_reader'), 'platform', NULL, NULL,
   CASE WHEN i = 451 THEN now() - interval '2 days' ELSE now() - interval '1 hour' END, CASE WHEN i = 451 THEN now() - interval '1 day' END
 FROM generate_series(1, 451) i""")
ENDED = "many451@example.ac.in"; ENDED_ID = "f0000000-0000-4000-8000-0000000001c3"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    errs = []
    def page(name, **kw):
        c = b.new_context(**kw); pg = c.new_page(); pg.add_init_script(SLOW); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(B + "/signin?next=/"); pg.get_by_label("Or another name").fill(name); pg.get_by_role("button", name="Sign in", exact=True).click()
        pg.wait_for_url(lambda u: "/signin" not in u); expect(pg.locator("h1")).to_have_text("Catalogue")
        return pg
    slow = lambda pg, rules: pg.evaluate("r => { window.__slow = r }", rules)
    # Warm the dev server: its first visit to a page may reload it (dependency
    # optimisation), which would drop the slow rules set by a check.
    w = page(who)
    for path in ["/staff/roles", "/staff/courses", f"/staff/runs/{DRAFT}", "/staff/runs", "/"]:
        w.goto(B + path); w.wait_for_load_state("networkidle"); w.wait_for_timeout(1500)
    w.context.close()

    def section(name, fn):
        # A section that cannot go on counts as failed; the next one still runs.
        try: fn()
        except Exception as e: bad.append(name + ' (stopped)'); print('FAIL', name, 'stopped:', str(e).splitlines()[0][:160])
    def s1():
        # 1. Roles.
        pg = page("boss"); pg.goto(B + "/staff/roles")
        rows = pg.locator("table tbody tr")
        check("roles: more than 400 grants still show a list", lambda: (expect(pg.get_by_role("heading", name="Role grants")).to_be_visible(), expect(rows.first).to_be_visible(timeout=15000), expect(pg.get_by_text("Incomplete results")).to_have_count(0)))
        check("roles: Load more is offered", lambda: expect(pg.get_by_role("button", name="Load more")).to_be_visible())
        first = rows.count()
        pg.get_by_role("button", name="Load more").click()
        check("roles: Load more adds the next page", lambda: expect(rows).not_to_have_count(first))
        # A Load more that fails keeps the rows, and can be tried again.
        expect(pg.get_by_role("button", name="Load more")).to_be_enabled(); have = rows.count()
        slow(pg, [{"m": "GET", "u": "/role-grants\\?.*cursor=", "d": 200, "fail": True}])
        pg.get_by_role("button", name="Load more").click()
        check("roles: a failed Load more keeps the rows and says so", lambda: (expect(pg.get_by_text(re.compile("^Could not load more grants"))).to_be_visible(), expect(rows).to_have_count(have), expect(pg.get_by_role("button", name="Try again")).to_be_enabled()))
        slow(pg, []); pg.get_by_role("button", name="Try again").click()
        check("roles: Try again adds the next page", lambda: (expect(rows).not_to_have_count(have), expect(pg.get_by_text(re.compile("^Could not load more grants"))).to_have_count(0)))
        # One person, by email: current grants hide an ended one, All shows it.
        pg.get_by_label("Person (exact email or user id, optional)").fill(ENDED); pg.get_by_role("button", name="Show").click()
        check("roles: an ended grant is not listed as current", lambda: expect(pg.get_by_text("No grants for this person at this scope.")).to_be_visible())
        pg.locator("label", has=pg.locator("span", has_text=re.compile("^Grants$"))).locator("select").select_option("All, with ended and not started"); pg.get_by_role("button", name="Show").click()
        check("roles: All lists the ended grant, with no End", lambda: (expect(rows).to_have_count(1), expect(rows.first).to_contain_text("repo_reader"), expect(rows.first.get_by_role("button", name="End")).to_have_count(0)))
        pg.get_by_label("Person (exact email or user id, optional)").fill("f0000000-0000-4000-8000-000000000005"); pg.get_by_role("button", name="Show").click()
        check("roles: a person by user id", lambda: (expect(rows).to_have_count(1), expect(rows.first).to_contain_text("repo_reader")))
        pg.get_by_label("Person (exact email or user id, optional)").fill("nobody@example.ac.in"); pg.get_by_role("button", name="Show").click()
        check("roles: an unknown email says so, and lists nothing", lambda: (expect(pg.get_by_text("No user has that email.")).to_be_visible(), expect(pg.locator("table")).to_have_count(0)))
        # One role: the 450 repo_reader grants, and none of another role.
        pg.get_by_label("Person (exact email or user id, optional)").fill("")
        role = pg.locator("label", has=pg.locator("span", has_text=re.compile("^Of role$"))).locator("select")
        role.select_option("repo_reader"); pg.get_by_role("button", name="Show").click()
        check("roles: one role's grants", lambda: (expect(rows.first).to_contain_text("repo_reader"), expect(pg.locator("table caption")).to_contain_text("role repo_reader"), expect(rows.filter(has_not_text="repo_reader")).to_have_count(0)))
        role.select_option("author"); pg.get_by_role("button", name="Show").click()
        check("roles: a role with no grants here says so", lambda: expect(pg.get_by_text("No author grants at this scope.")).to_be_visible())

    section('1. Roles.', s1)
    def s2():
        # 2. Courses: failures after leaving the page.
        org = lambda: pg.locator("label", has=pg.locator("span", has_text=re.compile("^Organisation$"))).locator("select")
        def courses():
            pg.goto(B + "/staff/courses"); expect(org()).to_contain_text(ORG_NAME); org().select_option(ORG_NAME)
        pg = page(who); courses(); row = pg.locator("tr", has_text=COURSE)
        expect(row).to_be_visible()
        row.get_by_role("button", name="Edit").click(); expect(pg.get_by_label("Title").first).to_be_enabled()
        slow(pg, [{"m": "PATCH", "u": "/courses/", "d": 2500, "fail": True}])
        pg.get_by_role("button", name="Save").click(); pg.get_by_role("link", name=re.compile("^Runs$")).first.click()
        check("courses: a save that fails after leaving is reported", lambda: expect(pg.get_by_text(re.compile(f'Saving the course "{COURSE}" failed'))).to_be_visible(timeout=8000))
        courses(); row = pg.locator("tr", has_text=COURSE); expect(row).to_be_visible()
        row.get_by_role("button", name="New run").click(); pg.get_by_label("Run name").fill("Late run")
        slow(pg, [{"m": "POST", "u": "/runs$", "d": 2500, "fail": True}])
        pg.get_by_role("button", name="Create run").click(); pg.get_by_role("link", name=re.compile("^Runs$")).first.click()
        check("courses: a Create run that fails after leaving is reported", lambda: expect(pg.get_by_text(re.compile('Creating the run "Late run" in .* failed'))).to_be_visible(timeout=8000))
        courses(); expect(pg.get_by_label("Slug")).to_be_visible()
        pg.get_by_label("Slug").fill("fu-late-" + uuid.uuid4().hex[:4]); pg.get_by_label("Title").first.fill("Late course"); pg.get_by_label("Summary").first.fill("x")
        slow(pg, [{"m": "POST", "u": "/courses$", "d": 2500, "fail": True}])
        pg.get_by_role("button", name="Create course").click(); pg.get_by_role("link", name=re.compile("^Runs$")).first.click()
        check("courses: a Create course that fails after leaving is reported", lambda: expect(pg.get_by_text(re.compile('Creating the course "Late course" failed'))).to_be_visible(timeout=8000))

    section('2. Courses: failures after leaving the page.', s2)
    def s3():
        # 3. Manage run: 412, and its reload ends after the page was left.
        pg = page(who)
        pg.goto(B + f"/staff/runs/{DRAFT}"); cap = pg.get_by_label("Capacity (empty for no limit)"); expect(cap).to_be_enabled()
        cap.fill("31"); run, et = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 32}, et)
        slow(pg, [{"m": "GET", "u": f"/runs/{DRAFT}$", "d": 6000, "after": True}])
        pg.get_by_role("button", name="Save").click(); pg.wait_for_timeout(600)
        # While it reloads, the page shows Loading: the person leaves by the header.
        pg.get_by_role("link", name=re.compile("^Runs$")).first.click()
        expect(pg.locator("h1")).not_to_have_text(re.compile("Manage"))
        msg = pg.get_by_role("status")
        expect(msg).to_contain_text("not saved", timeout=12000)
        check("run 412 after leaving: the message stands on its own", lambda: (expect(msg).to_contain_text("were not saved: the run was changed by someone else first"), expect(msg).not_to_contain_text("see above"), expect(msg).not_to_contain_text("Their version is loaded")))
        # The same, but someone else signs in before the reload ends: no message for them.
        slow(pg, [])
        pg.goto(B + f"/staff/runs/{DRAFT}"); expect(cap).to_be_enabled(); cap.fill("41")
        run, et = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 42}, et)
        slow(pg, [{"m": "GET", "u": f"/runs/{DRAFT}$", "d": 6000, "after": True}])
        pg.get_by_role("button", name="Save").click(); pg.wait_for_timeout(600)
        pg.get_by_role("button", name="Sign out").click()
        pg.get_by_role("link", name="Sign in").first.click(); pg.get_by_label("Or another name").fill("asha"); pg.get_by_role("button", name="Sign in", exact=True).click()
        pg.wait_for_timeout(8000)
        check("run 412 after a sign-out: the next person sees no message", lambda: expect(pg.get_by_role("status")).not_to_contain_text("not saved"))
        slow(pg, [])

    section('3. Manage run: 412, and its reload ends after the page was left.', s3)
    def s4():
        # 4. A save whose answer was lost, then Save again.
        pg = page(who); pg.goto(B + f"/staff/runs/{DRAFT}"); cap = pg.get_by_label("Capacity (empty for no limit)"); expect(cap).to_be_enabled()
        cap.fill("20"); slow(pg, [{"m": "PATCH", "u": f"/runs/{DRAFT}$", "d": 0, "lose": True}])
        pg.get_by_role("button", name="Save").click(); expect(cap).to_be_enabled(); pg.wait_for_timeout(500)
        pg.get_by_role("button", name="Save").click()
        check("lost answer, Save again: says it is saved already", lambda: (expect(pg.get_by_role("status")).to_contain_text("Saved already"), expect(pg.get_by_role("status")).not_to_contain_text("you typed 20, now 20"), expect(cap).to_have_value("20")))

    section('4. A save whose answer was lost, then Save again.', s4)
    def s5():
        # 5. A phone: the message after Save is in view.
        ph = page(who, viewport={"width": 390, "height": 740}, is_mobile=True, has_touch=True)
        ph.goto(B + f"/staff/runs/{DRAFT}"); cap = ph.get_by_label("Capacity (empty for no limit)"); expect(cap).to_be_enabled()
        # A refusal that does not reload the page: the message is at the top, the
        # person at the bottom, by Save.
        cap.fill("many"); save = ph.get_by_role("button", name="Save"); save.scroll_into_view_if_needed(); save.click()
        status = ph.get_by_role("status")
        def in_view():
            expect(status).to_contain_text("422 validation")
            ph.wait_for_timeout(900)
            box = status.bounding_box(); assert box and box["y"] >= -1 and box["y"] + box["height"] <= 740 + 1, f"message at y={box and box['y']}"
        check("phone: the message after Save is in view", in_view)
        # The same refusal again: the message does not change, but is brought into view again.
        save.scroll_into_view_if_needed(); ph.wait_for_timeout(300)
        assert status.bounding_box()["y"] < -1, "the message should be out of view before the second Save"
        save.click()
        check("phone: the same message a second time is in view again", in_view)

    section('5. A phone: the message after Save is in view.', s5)
    def s6():
        # 6. Audit: a Load more that fails keeps the events (pages from a stub route).
        pg = page("boss"); calls = []
        def audit(route):
            u = route.request.url; calls.append(u)
            if "cursor=" in u and len([c for c in calls if "cursor=" in c]) == 1:
                return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"type": "https://commons.example/problems/internal", "title": "Internal error", "status": 500}))
            n = "m" if "cursor=" in u else ""
            items = [{"id": f"e{i}{n}", "occurred_at": "2026-12-29T10:00:00+05:30", "action": "run.approve", "actor": None, "object": None, "client_ip": None, "detail": {}} for i in range(3)]
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"items": items, "next_cursor": None if n else "c1"}))
        pg.route(re.compile(r".*/audit-events.*"), audit)
        pg.goto(B + "/admin/audit"); rows = pg.locator("table tbody tr"); expect(rows).to_have_count(3)
        pg.get_by_role("button", name="Load more").click()
        check("audit: a failed Load more keeps the events and says so", lambda: (expect(pg.get_by_text(re.compile("^Could not load more events"))).to_be_visible(), expect(rows).to_have_count(3), expect(pg.get_by_role("button", name="Try again")).to_be_enabled()))
        pg.get_by_role("button", name="Try again").click()
        check("audit: Try again adds the next page", lambda: (expect(rows).to_have_count(6), expect(pg.get_by_role("button", name="Load more")).to_have_count(0)))
    section('6. Audit: a failed Load more.', s6)
    def s7():
        # 7. A date typed in UTC, saved but its answer lost: Save again says saved already.
        pg = page(who); pg.goto(B + f"/staff/runs/{DRAFT}"); start = pg.get_by_label("starts at", exact=True); expect(start).to_be_enabled()
        start.fill("2027-02-01T05:30:00Z"); slow(pg, [{"m": "PATCH", "u": f"/runs/{DRAFT}$", "d": 0, "lose": True}])
        pg.get_by_role("button", name="Save").click(); expect(start).to_be_enabled(); pg.wait_for_timeout(500)
        pg.get_by_role("button", name="Save").click()
        check("utc date, answer lost, Save again: saved already", lambda: (expect(pg.get_by_role("status")).to_contain_text("Saved already"), expect(pg.get_by_role("status")).not_to_contain_text("not saved")))
        check("utc date: the form now shows it as the API gives it", lambda: expect(start).to_have_value(re.compile(r"^2027-02-01T(05:30:00(\.0+)?Z|11:00:00(\.0+)?\+05:30)$")))
        start.fill("2027-02-01T05:30:00Z"); pg.get_by_role("button", name="Save").click()
        check("utc date typed again, same instant: nothing changed", lambda: expect(pg.get_by_role("status")).to_contain_text("Nothing changed"))
        # The same through a 412: the date is saved already, so it is not listed as lost.
        run, et = api("GET", f"/runs/{DRAFT}", who); pg.goto(B + f"/staff/runs/{DRAFT}"); expect(start).to_be_enabled()
        start.fill("2027-03-01T03:30:00Z"); api("PATCH", f"/runs/{DRAFT}", who, {"starts_at": "2027-03-01T09:00:00+05:30"}, et)
        pg.get_by_role("button", name="Save").click()
        check("utc date, 412 with the same instant: saved already", lambda: (expect(pg.get_by_role("status")).to_contain_text("Saved already"), expect(pg.get_by_role("status")).not_to_contain_text("not saved")))
    section('7. A date typed in UTC counts as saved.', s7)
    check("no page errors", lambda: errs == [] or (_ for _ in ()).throw(AssertionError(errs[:3])))
    b.close()

print(f"\n{ok} passed, {len(bad)} failed", bad)
sys.exit(1 if bad else 0)
