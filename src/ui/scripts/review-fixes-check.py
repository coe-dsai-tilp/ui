"""Live mode: the fixes from the second review of PR #7, each with a slow or
late answer. Needs Core (final-api) with a fresh database and the bootstrap
platform admin dev|boss, and this UI with `npm run dev:api` (5173).

Lists that the seed cannot fill (a long audit log, a long consent ledger, a
failing question bank) are stood in for with route answers; the page code is
the real one.
"""
import json, os, re, sys, time, uuid, urllib.request, urllib.error
from playwright.sync_api import sync_playwright, expect

B = os.getenv("UI_BASE", "http://localhost:5173"); API = os.getenv("CORE_API", "http://localhost:8080/api/v1")
ORG = "0e000000-0000-4000-8000-000000000002"; DRAFT = "d0000000-0000-4000-8000-000000000005"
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
# window.__slow rules: {m, u, d, after}. after: send now, hold the answer d ms.
SLOW = """(() => { const f = window.fetch; window.fetch = async (...a) => {
  const u = String(a[0] && a[0].url || a[0]); const m = ((a[1] && a[1].method) || (a[0] && a[0].method) || 'GET').toUpperCase();
  const rule = (window.__slow || []).find(r => r.m === m && new RegExp(r.u).test(u));
  if (!rule) return f(...a);
  if (rule.after) { const res = await f(...a); await new Promise(r => setTimeout(r, rule.d)); return res; }
  await new Promise(r => setTimeout(r, rule.d)); return f(...a); }; })()"""

ON = {"date_of_birth": "1985-01-01", "consents": [{"purpose": "platform_use", "action": "grant", "notice_version": "https://github.com/coe-dsai-tilp/commons/blob/demo/notices/platform.md", "notice_sha256": "1f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a7988"}]}
# The bootstrap admin must be on-boarded before it may grant roles (409: already done).
api("GET", "/users/me")
try: api("POST", "/users/me/onboarding", "boss", ON)
except urllib.error.HTTPError as e:
    if e.code != 409: raise
who = "kesh" + uuid.uuid4().hex[:6]
api("GET", "/users/me", who); api("POST", "/users/me/onboarding", who, ON)
mid = api("GET", "/users/me", who)[0]["id"]
api("POST", "/role-grants", body={"user": mid, "roles": ["org_admin"], "scope": {"type": "org", "id": ORG}})
api("POST", "/role-grants", body={"user": mid, "roles": ["log_auditor"], "scope": {"type": "platform"}})
TWO = "Review Course " + uuid.uuid4().hex[:6]
# A second course in the org, for the row checks.
api("POST", f"/orgs/{ORG}/courses", who, {"slug": "rv-" + uuid.uuid4().hex[:6], "title": TWO, "summary": "Second"})

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"]); pg = b.new_page(); pg.add_init_script(SLOW)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    slow = lambda rules: pg.evaluate("r => { window.__slow = r }", rules)
    def signin(name):
        pg.goto(B + "/signin?next=/"); pg.get_by_label("Or another name").fill(name); pg.get_by_role("button", name="Sign in", exact=True).click()
        pg.wait_for_url(lambda u: "/signin" not in u); expect(pg.locator("h1")).to_have_text("Catalogue")
    signin(who)

    # 1. Manage run: the fields are locked while a save is out, a colleague's
    #    change made meanwhile shows after it, and the next Save keeps it.
    run, et = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 77}, et)
    pg.goto(B + f"/staff/runs/{DRAFT}"); name = pg.get_by_label("Name", exact=True); expect(name).to_be_visible()
    cap = pg.get_by_label("Capacity (empty for no limit)")
    check("manage run: shows capacity 77", lambda: expect(cap).to_have_value("77"))
    slow([{"m": "PATCH", "u": "/runs/", "d": 2500, "after": True}])
    name.fill("Name sent"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(500)
    check("manage run: the fields are disabled while the save is out", lambda: (expect(name).to_be_disabled(), expect(cap).to_be_disabled(), expect(pg.get_by_label("Access mode")).to_be_disabled()))
    _, et2 = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 88}, et2)
    pg.wait_for_timeout(3500); slow([])
    check("manage run: after the save, the colleague's capacity (88) and the saved name show", lambda: (expect(pg.get_by_label("Capacity (empty for no limit)")).to_have_value("88"), expect(pg.get_by_label("Name", exact=True)).to_have_value("Name sent"), expect(pg.get_by_label("Name", exact=True)).to_be_enabled()))
    pg.get_by_label("Name", exact=True).fill("Name two"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(1500)
    r = api("GET", f"/runs/{DRAFT}", who)[0]
    check("manage run: the next Save keeps 88", lambda: (r["capacity"] == 88 and r["name"] == "Name two") or (_ for _ in ()).throw(AssertionError((r["capacity"], r["name"]))))
    # The review's case, on the same field: a colleague sets 50 while a save is out.
    _, et4 = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 10}, et4)
    pg.goto(B + f"/staff/runs/{DRAFT}"); expect(pg.get_by_label("Name", exact=True)).to_be_visible()
    slow([{"m": "PATCH", "u": "/runs/", "d": 2500, "after": True}])
    pg.get_by_label("Name", exact=True).fill("Name three"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(500)
    _, et5 = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 50}, et5)
    check("manage run: Capacity cannot be typed in while the save is out", lambda: expect(pg.get_by_label("Capacity (empty for no limit)")).to_be_disabled())
    pg.wait_for_timeout(3500); slow([])
    check("manage run: then it shows the colleague's 50", lambda: expect(pg.get_by_label("Capacity (empty for no limit)")).to_have_value("50"))
    pg.get_by_label("Name", exact=True).fill("Name four"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(1200)
    check("manage run: and 50 is not overwritten", lambda: (api("GET", f"/runs/{DRAFT}", who)[0]["capacity"] == 50) or (_ for _ in ()).throw(AssertionError("overwritten")))

    # 1b. A 412 loads the newer version and says what was not saved, with both values.
    pg.goto(B + f"/staff/runs/{DRAFT}"); expect(pg.get_by_label("Name", exact=True)).to_be_visible()
    _, et3 = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"name": "Renamed by colleague", "capacity": 60}, et3)
    pg.get_by_label("Capacity (empty for no limit)").fill("99"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(1500)
    check("manage run 412: says what was not saved, with the colleague's value", lambda: (expect(pg.get_by_text(re.compile(r"capacity \(you typed 99, now 60\)"))).to_be_visible(), expect(pg.get_by_label("Capacity (empty for no limit)")).to_have_value("60"), expect(pg.get_by_label("Name", exact=True)).to_have_value("Renamed by colleague")))
    r = api("GET", f"/runs/{DRAFT}", who)[0]
    check("manage run 412: the colleague's values are kept", lambda: (r["capacity"] == 60 and r["name"] == "Renamed by colleague") or (_ for _ in ()).throw(AssertionError((r["capacity"], r["name"]))))
    # 1c. If the reload after a 412 fails, the page says so.
    pg.goto(B + f"/staff/runs/{DRAFT}"); expect(pg.get_by_label("Name", exact=True)).to_be_visible()
    _, et6 = api("GET", f"/runs/{DRAFT}", who); api("PATCH", f"/runs/{DRAFT}", who, {"capacity": 61}, et6)
    state = {"fail": False}
    def runs_get(route):
        if route.request.method == "PATCH": state["fail"] = True; return route.continue_()
        if route.request.method == "GET" and state["fail"]: return route.fulfill(status=503, content_type="application/problem+json", body=json.dumps({"title": "Service unavailable", "status": 503}))
        return route.continue_()
    pg.route(re.compile(rf".*/runs/{DRAFT}$"), runs_get)
    pg.get_by_label("Capacity (empty for no limit)").fill("98"); pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(1500)
    check("manage run 412: a failed reload is said, not hidden", lambda: expect(pg.get_by_text(re.compile("their version could not be loaded"))).to_be_visible())
    pg.unroute(re.compile(rf".*/runs/{DRAFT}$"))

    # 2. Edit course: the fields wait for the current version.
    courses = api("GET", f"/orgs/{ORG}/courses", who)[0]["items"]; c1 = next(c for c in courses if c["slug"] == "data-structures"); c2 = next(c for c in courses if c["title"] == TWO)
    pg.goto(B + "/staff/courses"); pg.get_by_label("Organisation").select_option(label="Thapar Demo University"); pg.wait_for_timeout(800)
    cur, cet = api("GET", f"/courses/{c1['slug']}", who); api("PATCH", f"/courses/{c1['slug']}", who, {"summary": "Changed by a colleague"}, cet)
    row = lambda t: pg.locator("tr", has=pg.get_by_role("link", name=t))
    slow([{"m": "GET", "u": f"/courses/{c1['slug']}$", "d": 1500}])
    row(c1["title"]).get_by_role("button", name="Edit").click(); pg.wait_for_timeout(200)
    check("edit course: Summary is disabled while the course loads", lambda: expect(pg.get_by_label("Summary", exact=True).first).to_be_disabled())
    check("edit course: says it is loading", lambda: expect(pg.get_by_text("Loading the current version of the course...")).to_be_visible())
    pg.wait_for_timeout(1800); slow([])
    summ = pg.get_by_label("Summary", exact=True).first
    check("edit course: then enabled with the colleague's summary", lambda: (expect(summ).to_be_enabled(), expect(summ).to_have_value("Changed by a colleague")))
    # 3. Typing while Save runs: the fields are locked, so nothing is lost.
    summ.fill("My summary"); slow([{"m": "PATCH", "u": "/courses/", "d": 1500}])
    pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(200)
    check("edit course: fields are disabled while saving", lambda: expect(pg.get_by_label("Summary", exact=True).first).to_be_disabled())
    pg.wait_for_timeout(1800); slow([])
    check("edit course: the save went through", lambda: (api("GET", f"/courses/{c1['slug']}", who)[0]["summary"] == "My summary") or (_ for _ in ()).throw(AssertionError("not saved")))
    # 4. While a save is out, Edit, New run, Cancel and the organisation wait,
    #    so a failed save is always shown under its own course.
    row(c1["title"]).get_by_role("button", name="Edit").click(); pg.wait_for_timeout(800)
    _, cet = api("GET", f"/courses/{c1['slug']}", who); api("PATCH", f"/courses/{c1['slug']}", who, {"summary": "Colleague again"}, cet)
    slow([{"m": "PATCH", "u": "/courses/", "d": 1500}])
    pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(200)
    check("edit course: Edit, New run, Cancel and the organisation wait for the save", lambda: (expect(row(c2["title"]).get_by_role("button", name="Edit")).to_be_disabled(), expect(row(c2["title"]).get_by_role("button", name="New run")).to_be_disabled(), expect(pg.get_by_role("button", name="Cancel")).to_be_disabled(), expect(pg.get_by_label("Organisation")).to_be_disabled()))
    pg.wait_for_timeout(1800); slow([])
    check("edit course: the failed save (412) is shown under its course", lambda: expect(pg.get_by_text(re.compile("Someone changed this course"))).to_be_visible())
    # Create run: the same, and its failure shows.
    pg.get_by_role("button", name="Cancel").click()
    row(c2["title"]).get_by_role("button", name="New run").click(); pg.get_by_label("Run name").fill("Slow run")
    def failrun(route):
        if route.request.method == "POST": return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"title": "Internal error", "status": 500}))
        return route.continue_()
    pg.route(re.compile(r".*/courses/[^/]+/runs$"), failrun); slow([{"m": "POST", "u": "/runs$", "d": 1500}])
    pg.get_by_role("button", name="Create run").click(); pg.wait_for_timeout(200)
    check("new run: Cancel and Edit wait while Create run is out", lambda: (expect(pg.get_by_role("button", name="Cancel")).to_be_disabled(), expect(row(c1["title"]).get_by_role("button", name="Edit")).to_be_disabled()))
    pg.wait_for_timeout(1800); slow([]); pg.unroute(re.compile(r".*/courses/[^/]+/runs$"))
    check("new run: its failure is shown", lambda: expect(pg.get_by_text(re.compile("500 Internal error"))).to_be_visible())
    pg.get_by_role("button", name="Cancel").click()
    # The 412 still shows for its own course.
    row(c1["title"]).get_by_role("button", name="Edit").click(); pg.wait_for_timeout(800)
    _, cet = api("GET", f"/courses/{c1['slug']}", who); api("PATCH", f"/courses/{c1['slug']}", who, {"summary": "Colleague third"}, cet)
    pg.get_by_role("button", name="Save", exact=True).click(); pg.wait_for_timeout(800)
    check("edit course: a 412 shows under its own course", lambda: expect(pg.get_by_text(re.compile("Someone changed this course"))).to_be_visible())

    # 6. The real audit log, as a log auditor, with page_size_max below 50.
    os.system("psql -q -h /tmp -U postgres -d commons_dev -c \"update platform_setting set value='10' where key='page_size_max'\" >/dev/null")
    pg.goto(B + "/admin/audit"); pg.wait_for_timeout(1500)
    check("audit: with page_size_max 10 the real log loads", lambda: (expect(pg.locator("tbody tr").first).to_be_visible(), expect(pg.get_by_text("No events")).to_have_count(0), expect(pg.get_by_role("alert")).to_have_count(0)))
    os.system("psql -q -h /tmp -U postgres -d commons_dev -c \"update platform_setting set value='100' where key='page_size_max'\" >/dev/null")

    # New course: the organisation waits for Create course, and its failure shows in its box.
    pg.goto(B + "/staff/courses"); pg.get_by_label("Organisation").select_option(label="Thapar Demo University"); pg.wait_for_timeout(800)
    pg.get_by_label("Slug").fill("data-structures"); pg.get_by_label("Title", exact=True).last.fill("Duplicate"); pg.get_by_label("Summary", exact=True).last.fill("x")
    slow([{"m": "POST", "u": "/courses$", "d": 1500}])
    pg.get_by_role("button", name="Create course").click(); pg.wait_for_timeout(200)
    check("new course: the organisation cannot change while Create course is out", lambda: expect(pg.get_by_label("Organisation")).to_be_disabled())
    pg.wait_for_timeout(1800); slow([])
    newbox = pg.locator("section", has=pg.get_by_role("heading", name="New course in Thapar Demo University"))
    check("new course: its failure (slug taken) is shown in its box", lambda: expect(newbox).to_contain_text(re.compile("slug|exists|taken|409", re.I)))

    # Platform admin pages.
    pg.get_by_role("button", name="Sign out").click(); pg.wait_for_timeout(400); signin("boss")
    # 5, 6. Audit log: no limit sent; a filter change ends a "Load more".
    seen = []
    def audit(route):
        u = route.request.url; seen.append(u)
        if "cursor=" in u: time.sleep(0)  # the page holds it (window.__slow)
        items = [{"id": f"e{i}{'m' if 'cursor=' in u else ''}", "occurred_at": "2026-12-29T10:00:00+05:30", "action": "run.approve", "actor": None, "object": None, "client_ip": None, "detail": {}} for i in range(3)]
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"items": items, "next_cursor": None if "cursor=" in u else "c1"}))
    pg.route(re.compile(r".*/audit-events.*"), audit)
    pg.goto(B + "/admin/audit"); expect(pg.get_by_role("button", name="Load more")).to_be_visible()
    check("audit: no limit is sent", lambda: all("limit=" not in u for u in seen) or (_ for _ in ()).throw(AssertionError(seen)))
    slow([{"m": "GET", "u": "cursor=", "d": 2000}])
    pg.get_by_role("button", name="Load more").click(); pg.wait_for_timeout(200)
    pg.get_by_label(re.compile("^Filter by action")).fill("run.approve"); pg.get_by_role("button", name="Filter", exact=True).click(); pg.wait_for_timeout(2500); slow([])
    check("audit: after a filter change, Load more is usable", lambda: (expect(pg.get_by_role("button", name="Load more")).to_be_enabled(), expect(pg.get_by_role("button", name="Loading...")).to_have_count(0)))
    pg.unroute(re.compile(r".*/audit-events.*"))

    # 7. Privacy: older consents can be read.
    got = {}
    def consents(route):
        u = route.request.url
        if route.request.method != "GET": return route.continue_()
        if "cursor=" in u:
            first = got["first"]
            body = {"items": [{**first["items"][0], "id": "older-1", "recorded_at": "2026-01-01T09:00:00+05:30", "purpose": "older_purpose"}], "state": first["state"], "next_cursor": None}
        else:
            got["first"] = route.fetch().json(); body = {**got["first"], "next_cursor": "older"}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
    pg.route(re.compile(r".*/users/me/consents(\?.*)?$"), consents)
    pg.goto(B + "/me/privacy"); btn = pg.get_by_role("button", name="Show older consents")
    check("privacy: a Show older button when there is more", lambda: expect(btn).to_be_visible())
    btn.click(); pg.wait_for_timeout(800)
    check("privacy: older consents are added, and the button goes", lambda: (expect(pg.get_by_role("cell", name="older_purpose")).to_be_visible(), expect(btn).to_have_count(0)))
    pg.unroute(re.compile(r".*/users/me/consents(\?.*)?$"))

    # 8. Users: the email box is locked while Suspend runs, and the answer shows.
    pg.goto(B + "/admin/users"); em = pg.get_by_label("User's exact email"); em.fill(f"{who}@example.ac.in")
    u = api("GET", f"/users/{mid}")[0]; em.fill(u["email"]); pg.get_by_role("button", name="Find").click(); pg.wait_for_timeout(1000)
    pg.get_by_label("Reason", exact=True).fill("Review test"); slow([{"m": "POST", "u": "/suspend$", "d": 1500}])
    pg.get_by_role("button", name="Suspend", exact=True).click(); pg.wait_for_timeout(200)
    check("users: the email box is locked while Suspend runs", lambda: expect(em).to_be_disabled())
    pg.wait_for_timeout(1800); slow([])
    check("users: the result is shown", lambda: (expect(pg.get_by_text("Suspended. The user is told by a notice.")).to_be_visible(), expect(em).to_be_enabled()))
    pg.get_by_label("Reason", exact=True).fill("Done"); pg.get_by_role("button", name="Unsuspend").click(); pg.wait_for_timeout(1000)
    check("users: unsuspend works", lambda: expect(pg.get_by_text("Unsuspended.")).to_be_visible())

    # 9. Question bank: after a failed read, Show on the same course reads again.
    fails = {"n": 1}
    def qb(route):
        u = route.request.url; m = re.search(r"/versions/(\d+)$", u)
        if not m and fails["n"]: fails["n"] -= 1; return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"title": "Internal error", "status": 500}))
        if m and m.group(1) == "2": return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"title": "Internal error", "status": 500}))
        body = {"items": [{"id": "v2", "version_no": 2, "note": None, "created_at": "2026-12-02T10:00:00Z"}, {"id": "v1", "version_no": 1, "note": None, "created_at": "2026-12-01T10:00:00Z"}], "next_cursor": None} if not m else {"id": "v1", "version_no": 1, "note": None, "created_at": "x", "question_ids": [{"id": "q1", "tags": []}]}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
    pg.route(re.compile(r".*/question-bank/versions(/\d+)?$"), qb)
    pg.goto(B + "/staff/question-banks"); pg.get_by_label("Course slug").fill("data-structures"); show = pg.get_by_role("button", name="Show", exact=True).first
    show.click(); pg.wait_for_timeout(700)
    check("question bank: the failed read is shown", lambda: expect(pg.get_by_role("alert")).to_be_visible())
    show.click(); pg.wait_for_timeout(700)
    check("question bank: Show on the same course reads again", lambda: expect(pg.locator("table caption")).to_contain_text("data-structures"))
    rows = pg.locator("tbody").get_by_role("button", name="Show")
    rows.nth(0).click(); pg.wait_for_timeout(600)
    check("question bank: a failed version keeps the list", lambda: (expect(pg.get_by_text(re.compile("^Version 2:"))).to_be_visible(), expect(pg.locator("table caption")).to_be_visible()))
    rows.nth(1).click(); pg.wait_for_timeout(600)
    check("question bank: another version still opens", lambda: (expect(pg.get_by_role("heading", name=re.compile("^Version 1: 1 questions"))).to_be_visible(), expect(pg.get_by_text(re.compile("^Version 2:"))).to_have_count(0)))
    # The same kinds of fault, found in a sweep of the other screens.
    # Profile: a box changed during a save keeps its change; the saved one is refilled.
    pg.goto(B + "/me/profile"); nm = pg.get_by_label("Display name"); expect(nm).to_be_visible()
    tick = pg.get_by_label("I need extra time on timed items"); was = tick.is_checked()
    slow([{"m": "PATCH", "u": "/users/me$", "d": 1500, "after": True}])
    nm.fill("  Boss Spaced  "); pg.get_by_role("button", name="Save name").click(); pg.wait_for_timeout(300)
    tick.set_checked(not was); pg.wait_for_timeout(2000); slow([])
    check("profile: the saved name is refilled (trimmed)", lambda: expect(nm).to_have_value("Boss Spaced"))
    check("profile: the tick changed during the save stays", lambda: expect(tick).to_be_checked(checked=not was))
    # Roles: a reason typed while End runs is not cleared.
    pg.goto(B + "/staff/roles"); pg.wait_for_timeout(1500)
    endrow = pg.locator("tbody tr", has_text="log_auditor").filter(has=pg.get_by_role("button", name="End")).first
    rsn = pg.get_by_label("Reason for ending a grant"); rsn.fill("First reason")
    slow([{"m": "POST", "u": "/end$", "d": 1500}])
    endrow.get_by_role("button", name="End").click(); pg.wait_for_timeout(300); rsn.fill("Next reason typed"); pg.wait_for_timeout(2000); slow([])
    check("roles: a reason typed during End stays", lambda: expect(rsn).to_have_value("Next reason typed"))
    # Settings: each Save waits for its own answer.
    pg.goto(B + "/admin/settings"); pg.wait_for_timeout(1500)
    boxes = pg.locator("section, div").filter(has=pg.get_by_label("Value (JSON)")).filter(has=pg.get_by_role("button", name="Save"))
    keys = [k for k in ["page_size_default", "page_size_max"]]
    box = lambda k: pg.locator("*", has=pg.get_by_role("heading", name=k, exact=True)).filter(has=pg.get_by_role("button", name="Save")).last
    slow([{"m": "PUT", "u": "/settings/page_size_default$", "d": 600}, {"m": "PUT", "u": "/settings/page_size_max$", "d": 2500}])
    box("page_size_default").get_by_role("button", name="Save").click(); box("page_size_max").get_by_role("button", name="Save").click()
    pg.wait_for_timeout(1300)
    check("settings: a Save still out stays disabled after another one ends", lambda: expect(box("page_size_max").get_by_role("button", name="Save")).to_be_disabled())
    pg.wait_for_timeout(2000); slow([])
    check("settings: both saves end", lambda: (expect(box("page_size_max").get_by_role("button", name="Save")).to_be_enabled(), expect(box("page_size_default").get_by_role("button", name="Save")).to_be_enabled()))
    # A failed save is not lost when the page changes.
    PY = "d0000000-0000-4000-8000-000000000003"
    try: api("POST", f"/runs/{PY}/enrolments", "boss")
    except urllib.error.HTTPError as e:
        if e.code != 409: raise
    enr = next(x for x in api("GET", "/users/me/enrolments", "boss")[0]["items"] if x["run"]["id"] == PY)["id"]
    def failput(route):
        if route.request.method == "PUT": return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"title": "Internal error", "status": 500}))
        return route.continue_()
    pg.route(re.compile(r".*/progress/[^/]+$"), failput)
    pg.goto(B + f"/runs/{PY}/items/b71-001-01"); expect(pg.get_by_role("button", name="Mark done")).to_be_visible()
    slow([{"m": "PUT", "u": "/progress/", "d": 1500}])
    pg.get_by_role("button", name="Mark done").click(); pg.wait_for_timeout(200); pg.get_by_role("link", name="Next").click(); pg.wait_for_timeout(2000); slow([])
    check("lesson: a mark that fails after Next is still said, naming the lesson", lambda: expect(pg.get_by_text(re.compile(r'^".+" was not marked done: 500'))).to_be_visible())
    # Leaving the lesson page altogether: the failure is still said, on the new page.
    pg.goto(B + f"/runs/{PY}/items/b71-001-02"); expect(pg.get_by_role("button", name="Mark done")).to_be_visible()
    slow([{"m": "PUT", "u": "/progress/", "d": 1500}])
    pg.get_by_role("button", name="Mark done").click(); pg.wait_for_timeout(200)
    pg.evaluate("() => { const a = document.createElement('a'); a.href = '/me'; document.body.appendChild(a); a.click(); a.remove(); }"); pg.wait_for_timeout(2200); slow([])
    check("lesson: a mark that fails after leaving the page is still said", lambda: expect(pg.get_by_text(re.compile(r'^".+" was not marked done: 500'))).to_be_visible())
    # ... but not to someone who signed in since.
    pg.goto(B + f"/runs/{PY}/items/b71-001-02"); expect(pg.get_by_role("button", name="Mark done")).to_be_visible()
    # The answer is held until the next user has signed in and their page has settled.
    slow([{"m": "PUT", "u": "/progress/", "d": 7000}])
    pg.get_by_role("button", name="Mark done").click(); pg.wait_for_timeout(200)
    # Sign out and in again inside the app, as a person would: no page reload.
    pg.get_by_role("button", name="Sign out").click(); pg.wait_for_timeout(300)
    pg.evaluate("() => { const a = document.createElement('a'); a.href = '/signin?next=/'; document.body.appendChild(a); a.click(); a.remove(); }")
    pg.get_by_label("Or another name").fill(who); pg.get_by_role("button", name="Sign in", exact=True).click(); pg.wait_for_url(lambda u: "/signin" not in u)
    pg.wait_for_timeout(7500); slow([])
    check("lesson: the failure is not shown to the next user", lambda: expect(pg.get_by_text(re.compile("was not marked"))).to_have_count(0))
    pg.get_by_role("button", name="Sign out").click(); pg.wait_for_timeout(300); signin("boss")
    pg.goto(B + f"/me/enrolments/{enr}"); mk = pg.get_by_role("button", name=re.compile("^Mark .+ done$")).first; expect(mk).to_be_visible()
    slow([{"m": "PUT", "u": "/progress/", "d": 1500}])
    mk.click(); pg.wait_for_timeout(200)
    pg.evaluate("() => { const a = document.createElement('a'); a.href = '/me'; document.body.appendChild(a); a.click(); a.remove(); }"); pg.wait_for_timeout(2000); slow([])
    check("enrolment: a mark that fails after leaving the page is still said", lambda: expect(pg.get_by_text(re.compile(r"^Marking .+ done \(.+\) failed: 500"))).to_be_visible())
    pg.unroute(re.compile(r".*/progress/[^/]+$"))
    # Audit: after a failed read, Filter with the same text reads again.
    tries = {"n": 0}
    def audit2(route):
        tries["n"] += 1
        if tries["n"] == 1: return route.fulfill(status=500, content_type="application/problem+json", body=json.dumps({"title": "Internal error", "status": 500}))
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"items": [{"id": "x1", "occurred_at": "2026-12-29T10:00:00+05:30", "action": "run.approve", "actor": None, "object": None, "client_ip": None, "detail": {}}], "next_cursor": None}))
    pg.route(re.compile(r".*/audit-events.*"), audit2)
    pg.goto(B + "/admin/audit"); pg.wait_for_timeout(1000)
    check("audit: the failed read is shown", lambda: expect(pg.get_by_role("alert")).to_be_visible())
    pg.get_by_role("button", name="Filter", exact=True).click(); pg.wait_for_timeout(1000)
    check("audit: Filter with the same text reads again", lambda: expect(pg.get_by_role("cell", name="run.approve")).to_be_visible())
    pg.unroute(re.compile(r".*/audit-events.*"))
    check("no page errors", lambda: (not errs) or (_ for _ in ()).throw(AssertionError(errs[:3])))
    b.close()
print(f"\n{ok} passed, {len(bad)} failed"); [print(" -", x) for x in bad]
sys.exit(1 if bad else 0)
