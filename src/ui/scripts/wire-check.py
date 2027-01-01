"""Live check of the screens connected after the first pass: notices, profile,
privacy, platform settings, the audit log, role grants, users, courses (and
new runs), question banks, run revisions and the lesson page.

Needs the same setup as live-edge-check.py:
- the API (api repo, final-api) on http://localhost:8080 with
  APP_ENV=development DEV_AUTH=1 CORS_ORIGINS=http://localhost:5173, on a
  database made with `migrate up` and `migrate seed` (the demo data), with rbac,
- a platform admin "boss", made after the seed with pgdb's bootstrap script:
    psql "$DATABASE_URL" -v oidc_subject='dev|boss' -v email=boss@example.ac.in \\
      -f ../pgdb/src/core/bootstrap/platform_admin.sql
- the UI in live mode: `npm run dev:api` (http://localhost:5173),
- Python Playwright.

It signs in three new users each run, so it can run again on the same
database. It puts back the setting it changes, ends the grant it makes for
the learner and unsuspends the user it suspends. The org admin grant, the
course and run it creates, and the third user's erasure request stay.

UI_LIVE and API_URL override the addresses; CHROMIUM names a Chromium or
Chrome binary. Exits 1 on any failure or browser console error.
"""
import json, os, random, re, shutil, sys, urllib.error, urllib.request, uuid
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("UI_LIVE", "http://localhost:5173")
API_URL = os.environ.get("API_URL", "http://localhost:8080/api/v1")
CHROME = os.environ.get("CHROMIUM") or shutil.which("chromium") or None
results = []
errors = []
n = random.randint(10000, 99999)
LEARNER, ORGADMIN, LEAVER = f"w{n}l", f"w{n}o", f"w{n}x"


def api(who, method, path, body=None):
    headers = {"Authorization": f"Bearer dev:{who}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if method == "POST":
        headers["Idempotency-Key"] = str(uuid.uuid4())
    req = urllib.request.Request(API_URL + path, method=method, headers=headers,
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"setup {method} {path} as {who}: {e.code} {e.read().decode()[:200]}") from None


def check(name, fn):
    try:
        fn()
        results.append(("ok", name))
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", f"{name}: {str(e).splitlines()[0][:220]}"))


def main(p):
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page()
    pg.on("console", lambda m: m.type == "error" and not re.search(r"status of (4\d\d)", m.text) and errors.append(m.text))
    pg.on("pageerror", lambda e: errors.append(str(e)))
    h1 = lambda: pg.locator("h1")
    main_nav = lambda: pg.get_by_role("navigation", name="Main")
    account = lambda: pg.get_by_role("navigation", name="Account")

    def sign_in(name):
        pg.goto(BASE + "/signin?next=/")
        pg.get_by_label("Or another name").fill(name)
        pg.get_by_role("button", name="Sign in", exact=True).click()
        pg.wait_for_url(lambda u: "/signin" not in u)
        if "/onboarding" in pg.url:
            pg.get_by_label("Date of birth (YYYY-MM-DD)").fill("1995-05-05")
            pg.get_by_label(re.compile("Required: I agree")).check()
            pg.get_by_role("button", name="Finish on-boarding").click()
        expect(h1()).to_have_text("Catalogue")

    def box(title):
        return pg.locator("section").filter(has=pg.get_by_role("heading", name=title, exact=True))

    # A visitor: run pages link each lesson; a lesson asks them to sign in.
    pg.goto(BASE + "/runs/b71-001")
    pg.get_by_role("link", name="b71-001-01").click()
    check("a visitor opening a lesson is asked to sign in", lambda: (expect(h1()).to_have_text("b71-001-01"), expect(pg.get_by_text("Sign in to read this.")).to_be_visible(), expect(pg.get_by_role("link", name="Next")).to_be_visible()))

    # A new learner: notices, profile, and no admin pages.
    sign_in(LEARNER)
    check("a learner sees Notices and Profile, and no admin links", lambda: (
        expect(account().get_by_role("link", name="Notices")).to_be_visible(),
        expect(account().get_by_role("link", name="Profile")).to_be_visible(),
        expect(main_nav().get_by_role("link", name="Settings")).to_have_count(0),
        expect(main_nav().get_by_role("link", name="Audit log")).to_have_count(0),
        expect(main_nav().get_by_role("link", name="Roles")).to_have_count(0)))
    account().get_by_role("link", name="Notices").click()
    check("notices load from the API", lambda: (expect(h1()).to_have_text("Notices"), expect(pg.locator("main")).not_to_contain_text("Loading"), expect(pg.get_by_role("alert")).to_have_count(0)))
    unread = pg.get_by_role("button", name="Mark as read")
    if unread.count():
        before = unread.count()
        unread.first.click()
        check("mark as read", lambda: expect(unread).to_have_count(before - 1))
        pg.reload()
        check("read stays read after a reload", lambda: expect(unread).to_have_count(before - 1))

    account().get_by_role("link", name="Profile").click()
    check("profile shows the account from the API", lambda: (expect(h1()).to_have_text("Profile"), expect(pg.get_by_text(f"{LEARNER}@example.ac.in")).to_be_visible(), expect(pg.get_by_text("1995-05-05")).to_be_visible()))
    pg.get_by_label("Display name").fill("   ")
    pg.get_by_role("button", name="Save name").click()
    check("an empty name is refused by the API, under the box", lambda: expect(box("Display name").get_by_text(re.compile("Error: .*cannot be cleared"))).to_be_visible())
    pg.get_by_label("Display name").fill(f"Wired {n}")
    pg.get_by_role("button", name="Save name").click()
    check("the name is saved and the header shows it", lambda: (expect(box("Display name").get_by_role("status")).to_have_text("Saved."), expect(account().locator("strong")).to_have_text(f"Wired {n}")))
    pg.get_by_label("I need extra time on timed items").check()
    box("Accessibility").get_by_role("button", name="Save").click()
    check("accessibility needs are saved", lambda: expect(box("Accessibility").get_by_role("status")).to_have_text("Saved."))
    pg.reload()
    check("both stay after a reload", lambda: (expect(pg.get_by_label("Display name")).to_have_value(f"Wired {n}"), expect(pg.get_by_label("I need extra time on timed items")).to_be_checked()))
    for path in ["/admin/settings", "/admin/audit"]:
        pg.goto(BASE + path)
        check(f"{path} is 403 for a learner", lambda: expect(h1()).to_have_text("403 forbidden"))
    pg.goto(BASE + "/staff/roles")
    check("a learner cannot read platform grants", lambda: expect(pg.get_by_text(re.compile("cannot read the grants"))).to_be_visible())

    # The org admin to be: signed in once so the account exists.
    account().get_by_role("button", name="Sign out").click()
    sign_in(ORGADMIN)
    account().get_by_role("button", name="Sign out").click()

    # The platform admin: settings and role grants.
    sign_in("boss")
    check("the platform admin sees Settings and Roles", lambda: (
        expect(main_nav().get_by_role("link", name="Settings")).to_be_visible(),
        expect(main_nav().get_by_role("link", name="Roles")).to_be_visible()))
    main_nav().get_by_role("link", name="Settings").click()
    cap = box("anonymous_result_cap")
    check("settings load from the API", lambda: (expect(h1()).to_have_text("Platform settings"), expect(cap).to_be_visible()))
    original = cap.get_by_label("Value (JSON)").input_value()
    cap.get_by_label("Value (JSON)").fill("not json")
    cap.get_by_role("button", name="Save").click()
    check("a value that is not JSON is caught before sending", lambda: expect(cap.get_by_text(re.compile("Enter a JSON value"))).to_be_visible())
    cap.get_by_label("Value (JSON)").fill("-5")
    cap.get_by_role("button", name="Save").click()
    check("the API's validation is shown under the box", lambda: expect(cap.get_by_text(re.compile("^Error: "))).to_be_visible())
    new = "401" if original != "401" else "402"
    cap.get_by_label("Value (JSON)").fill(new)
    cap.get_by_role("button", name="Save").click()
    check("a valid value is saved and audited", lambda: expect(cap.get_by_role("status")).to_have_text("Saved and audited."))
    pg.reload()
    check("the saved value stays after a reload", lambda: expect(box("anonymous_result_cap").get_by_label("Value (JSON)")).to_have_value(new))
    box("anonymous_result_cap").get_by_label("Value (JSON)").fill(original)
    box("anonymous_result_cap").get_by_role("button", name="Save").click()
    check("the setting is put back", lambda: expect(box("anonymous_result_cap").get_by_role("status")).to_have_text("Saved and audited."))

    main_nav().get_by_role("link", name="Roles").click()
    grant_box = box("Grant a role")
    role_select, scope_select = grant_box.get_by_role("combobox").nth(0), grant_box.get_by_role("combobox").nth(1)
    check("platform grants load", lambda: (expect(h1()).to_have_text("Role grants"), expect(pg.locator("tbody tr", has_text="platform_admin")).not_to_have_count(0)))
    grant_box.get_by_label("User's exact email").fill(f"nobody{n}@example.ac.in")
    grant_box.get_by_role("button", name="Find").click()
    check("an unknown email is said so", lambda: expect(grant_box.get_by_text("No user has that email.")).to_be_visible())

    def find(who):
        grant_box.get_by_label("User's exact email").fill(f"{who}@example.ac.in")
        grant_box.get_by_role("button", name="Find").click()
        expect(grant_box.get_by_text(re.compile("^Selected: "))).to_be_visible()

    find(LEARNER)
    role_select.select_option("log_auditor")
    scope_select.select_option("platform")
    grant_box.get_by_role("button", name="Grant").click()
    row = pg.locator("tbody tr", has_text="log_auditor").filter(has=pg.get_by_role("button", name="End"))
    check("log_auditor is granted to the learner and listed", lambda: (expect(grant_box.get_by_role("status")).to_contain_text("Granted log_auditor"), expect(row).not_to_have_count(0)))
    role_select.select_option("author")
    scope_select.select_option("run")
    grant_box.get_by_label(re.compile("Run code")).fill("a3f-0b2")
    grant_box.get_by_role("button", name="Grant").click()
    check("a grant the admin may not make is refused, with the API's reason", lambda: expect(grant_box.get_by_role("alert")).to_contain_text("Not allowed to grant role author"))
    org = api(ORGADMIN, "GET", "/courses/intro-signals")["org"]["id"]
    find(ORGADMIN)
    role_select.select_option("org_admin")
    scope_select.select_option("org")
    grant_box.get_by_label("Org id").fill(org)
    grant_box.get_by_role("button", name="Grant").click()
    check("org_admin is granted at an org", lambda: expect(grant_box.get_by_role("status")).to_contain_text("Granted org_admin"))

    # The learner, now a log auditor, reads the audit log.
    account().get_by_role("button", name="Sign out").click()
    sign_in(LEARNER)
    check("a log auditor sees the Audit log link", lambda: expect(main_nav().get_by_role("link", name="Audit log")).to_be_visible())
    main_nav().get_by_role("link", name="Audit log").click()
    check("the audit log lists events, newest first", lambda: (expect(h1()).to_have_text("Audit events"), expect(pg.locator("tbody tr").first).to_contain_text("role.grant")))
    pg.get_by_label(re.compile("Filter by action")).fill("setting.update")
    pg.get_by_role("button", name="Filter").click()
    check("the filter asks the API for one action", lambda: (expect(pg.locator("tbody tr").first).to_contain_text("setting.update"), expect(pg.locator("tbody tr", has_text="role.grant")).to_have_count(0)))
    pg.get_by_label(re.compile("Filter by action")).fill("not an action")
    pg.get_by_role("button", name="Filter").click()
    check("a bad filter shows the API's message under the box", lambda: expect(pg.get_by_text(re.compile("^Error: "))).to_be_visible())

    # The platform admin ends the learner's grant.
    account().get_by_role("button", name="Sign out").click()
    sign_in("boss")
    main_nav().get_by_role("link", name="Roles").click()
    learner_id = api(LEARNER, "GET", "/users/me")["id"]
    row = pg.locator("tbody tr", has_text=learner_id).filter(has_text="log_auditor")
    row.get_by_role("button", name="End").click()
    check("ending a grant needs a reason", lambda: expect(pg.get_by_text("A reason is required.")).to_be_visible())
    pg.get_by_label("Reason for ending a grant").fill("Check finished")
    row.get_by_role("button", name="End").click()
    check("the grant is ended", lambda: expect(row.get_by_role("button", name="End")).to_have_count(0))

    # The platform admin: users (find, suspend, unsuspend, correct identity).
    main_nav().get_by_role("link", name="Users").click()
    expect(h1()).to_have_text("Users")
    pg.get_by_label("User's exact email").fill(f"{LEARNER}@example.ac.in")
    expect(pg.get_by_label("User's exact email")).to_have_value(f"{LEARNER}@example.ac.in")
    pg.get_by_role("button", name="Find").click()
    check("a user is found by email and read from the API", lambda: (expect(h1()).to_have_text("Users"), expect(pg.get_by_text(f"{LEARNER}@example.ac.in")).to_be_visible(), expect(pg.get_by_text("active", exact=True)).to_be_visible()))
    status = lambda: pg.get_by_role("status").filter(has_text=re.compile("."))
    pg.get_by_role("button", name="Suspend").click()
    check("suspending needs a reason", lambda: expect(pg.get_by_text("A reason is required.")).to_be_visible())
    pg.get_by_label("Reason", exact=True).fill("Check")
    pg.get_by_role("button", name="Suspend").click()
    check("the user is suspended", lambda: (expect(status()).to_contain_text("Suspended"), expect(pg.get_by_text("suspended", exact=True)).to_be_visible()))
    pg.get_by_label("Reason", exact=True).fill("Check finished")
    pg.get_by_role("button", name="Unsuspend").click()
    check("and unsuspended", lambda: expect(pg.get_by_text("active", exact=True)).to_be_visible())
    pg.get_by_label("New legal name").fill(f"Wire Learner {n}")
    pg.get_by_label("Reason for the correction").fill("Spelling from ID")
    pg.get_by_role("button", name="Correct").click()
    check("a locked identity is corrected, with a reason", lambda: (expect(status()).to_contain_text("Identity corrected"), expect(pg.get_by_role("heading", name=re.compile(f"Wire Learner {n}"))).to_be_visible()))

    # The learner: the lesson page and progress.
    account().get_by_role("button", name="Sign out").click()
    sign_in(LEARNER)
    # Winter 2026 (b71-001) is the running run of the demo data. It holds two
    # learners, so the org admin enrols this one with a learner grant, which
    # passes the capacity (api.md flow 4) and lets the check run again.
    winter = api(LEARNER, "GET", "/runs/b71-001")
    api(ORGADMIN, "POST", "/role-grants", {"user": api(LEARNER, "GET", "/users/me")["id"], "roles": ["learner"], "scope": {"type": "run", "id": "b71-001"}})
    pg.goto(BASE + f"/runs/{winter['id']}")
    pg.get_by_role("link", name="b71-001-02").click()
    check("the lesson page shows a gated lesson and its progress", lambda: (expect(h1()).to_have_text("b71-001-02"), expect(pg.get_by_text(re.compile("This lesson is gated"))).to_be_visible(), expect(pg.get_by_text("State: not started.")).to_be_visible()))
    pg.get_by_role("button", name="Mark in progress").click()
    check("a lesson is marked in progress", lambda: expect(pg.get_by_text("State: in progress.")).to_be_visible())
    pg.get_by_role("button", name="Mark done").click()
    check("then done", lambda: (expect(pg.get_by_text("State: done.")).to_be_visible(), expect(pg.get_by_role("button", name="Mark done")).to_have_count(0)))
    pg.get_by_role("link", name="Previous").click()
    check("Previous opens the lesson before", lambda: expect(h1()).to_have_text("b71-001-01"))
    pg.get_by_role("link", name="All progress in this run").click()
    check("the progress page agrees", lambda: expect(pg.get_by_text("b71-001-02: done")).to_be_visible())
    pg.goto(BASE + f"/runs/{winter['id']}/items/no-such-item")
    check("an unknown lesson is 404", lambda: expect(h1()).to_have_text("404 not found"))

    # A third user: privacy choices, then an erasure request.
    account().get_by_role("button", name="Sign out").click()
    sign_in(LEAVER)
    pg.goto(BASE + f"/runs/{winter['id']}/items/b71-001-01")
    # Winter 2026 lets any signed-in user read; without an enrolment there is no progress to keep.
    check("a signed-in user who is not enrolled reads the lesson but has no progress box", lambda: (expect(pg.get_by_text(re.compile("This lesson is gated"))).to_be_visible(), expect(pg.get_by_role("heading", name="Your progress")).to_have_count(0)))
    account().get_by_role("link", name="Privacy").click()
    check("privacy shows the consent ledger from the API", lambda: (expect(h1()).to_have_text("Privacy"), expect(pg.locator("tbody tr", has_text="platform_use")).to_have_count(1), expect(pg.get_by_text("marketing: not allowed.")).to_be_visible()))
    pg.get_by_role("button", name="Allow marketing").click()
    check("allowing marketing is recorded", lambda: (expect(pg.get_by_text("marketing: allowed.")).to_be_visible(), expect(pg.locator("tbody tr", has_text="marketing")).to_have_count(1)))
    pg.get_by_role("button", name="Withdraw marketing").click()
    check("withdrawing adds a second row: the ledger only grows", lambda: (expect(pg.get_by_text("marketing: not allowed.")).to_be_visible(), expect(pg.locator("tbody tr", has_text="marketing")).to_have_count(2)))
    check("Delete my account needs both boxes", lambda: expect(pg.get_by_role("button", name="Delete my account")).to_be_disabled())
    pg.get_by_label("I want my account and personal data erased").check()
    pg.get_by_label(re.compile("I understand this is irreversible")).check()
    pg.get_by_role("button", name="Delete my account").click()
    check("the erasure request is accepted and the account is pending", lambda: (expect(pg.get_by_text(re.compile("Erasure is pending"))).to_be_visible(), expect(account()).to_contain_text("erasure_pending")))

    # The org admin: run revisions and course-scope grants.
    account().get_by_role("button", name="Sign out").click()
    sign_in(ORGADMIN)
    run = next(r for r in api(ORGADMIN, "GET", "/runs")["items"] if r["short"] == "a3f-0b2")
    pg.goto(BASE + f"/staff/runs/{run['id']}")
    pg.get_by_role("link", name="Revisions").click()
    check("revisions of a run load from the API", lambda: (
        expect(h1()).to_have_text(re.compile("^Revisions: ")),
        expect(pg.locator("tbody tr").first).to_contain_text("(current)"),
        expect(box("Schedule of the current revision")).to_be_visible()))
    pg.goto(BASE + "/staff/roles")
    view = box("Grants")
    view.get_by_role("combobox").first.select_option("course")
    view.get_by_label("Course slug or id").fill("intro-signals")
    view.get_by_role("button", name="Show").click()
    check("an org admin lists the grants of a course in the org", lambda: (expect(view.locator("table caption")).to_contain_text("course intro-signals"), expect(view.get_by_role("alert")).to_have_count(0)))
    view.get_by_role("combobox").first.select_option("platform")
    view.get_by_role("button", name="Show").click()
    check("but not the platform's", lambda: expect(view.get_by_text(re.compile("cannot read the grants"))).to_be_visible())

    # The org admin: courses, a new run, question banks.
    check("an org admin sees Courses and Question banks", lambda: (expect(main_nav().get_by_role("link", name="Courses")).to_be_visible(), expect(main_nav().get_by_role("link", name="Question banks")).to_be_visible()))
    main_nav().get_by_role("link", name="Courses").click()
    pg.get_by_role("combobox").first.select_option("Indian Institute of Example")
    check("the org's courses load", lambda: (expect(h1()).to_have_text("Courses"), expect(pg.locator("tbody tr", has_text="Introduction to Signals")).to_have_count(1)))
    new_course = box("New course in Indian Institute of Example")
    new_course.get_by_label("Slug").fill("Not A Slug")
    new_course.get_by_label("Title").fill("X")
    new_course.get_by_role("button", name="Create course").click()
    check("a bad slug gets the API's message under the box", lambda: expect(new_course.get_by_text(re.compile("^Error: "))).to_be_visible())
    new_course.get_by_label("Slug").fill(f"wire-{n}")
    new_course.get_by_label("Title").fill(f"Wire course {n}")
    new_course.get_by_role("button", name="Create course").click()
    check("a course is created", lambda: (expect(new_course.get_by_role("status")).to_contain_text("Created"), expect(pg.locator("tbody tr", has_text=f"Wire course {n}")).to_have_count(1)))
    new_course.get_by_label("Slug").fill(f"wire-{n}")
    new_course.get_by_label("Title").fill("Again")
    new_course.get_by_role("button", name="Create course").click()
    check("a taken slug is refused", lambda: expect(new_course.get_by_text(re.compile("already in use"))).to_be_visible())
    pg.locator("tbody tr", has_text=f"Wire course {n}").get_by_role("button", name="Edit").click()
    pg.locator("tbody").get_by_label("Title").fill(f"Wire course {n} v2")
    pg.locator("tbody").get_by_label("Summary").fill("Changed by the check")
    pg.locator("tbody").get_by_role("button", name="Save").click()
    check("the course is edited (merge patch with If-Match)", lambda: expect(pg.locator("tbody tr", has_text=f"Wire course {n} v2")).to_have_count(1))
    pg.locator("tbody tr", has_text=f"Wire course {n} v2").get_by_role("button", name="New run").click()
    pg.get_by_role("button", name="Create run").click()
    check("a run needs a name", lambda: expect(pg.get_by_text("A name is required.")).to_be_visible())
    pg.get_by_label("Run name").fill("Check run")
    pg.get_by_role("button", name="Create run").click()
    check("a draft run is created", lambda: expect(pg.locator("tbody").get_by_role("status")).to_contain_text("Created draft run"))
    pg.get_by_role("link", name="Open it").click()
    check("and opens on its staff page", lambda: expect(h1()).to_have_text("Manage: Check run"))
    main_nav().get_by_role("link", name="Question banks").click()
    pg.get_by_label("Course slug").fill("intro-signals")
    pg.get_by_role("button", name="Show").click()
    check("the question bank of a course in the org loads", lambda: (expect(pg.locator("table caption")).to_contain_text("intro-signals"), expect(pg.get_by_role("alert")).to_have_count(0)))
    pg.get_by_label("Course slug").fill("data-structures")
    pg.get_by_role("button", name="Show").first.click()
    check("but not one in another org", lambda: expect(pg.get_by_text(re.compile("cannot read this question bank"))).to_be_visible())
    b.close()


with sync_playwright() as p:
    try:
        main(p)
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", f"stopped: {str(e).splitlines()[0][:200]}"))
for status, name in results:
    print(f"{status:4} {name}")
print("console errors:", "; ".join(errors) if errors else "none")
passed = sum(1 for s, _ in results if s == "ok")
print(f"{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) and not errors else 1)
