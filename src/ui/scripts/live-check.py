"""Live-mode check: the UI in live mode against a real Core API.

Needs, on this machine:
- the API (api repo, branch final-api) on http://localhost:8080 with
  APP_ENV=development DEV_AUTH=1 CORS_ORIGINS=http://localhost:5173, on a
  database freshly made with `migrate up` and `migrate seed` (the demo data),
- the UI in live mode: `npm run dev:api` (http://localhost:5173),
- Python Playwright.

It signs in a new learner, on-boards, enrols, records progress, withdraws,
enrols again and completes; then signs in as priya (author of the draft run
in the demo data), saves the run and submits it, and checks she is offered
no approve or send-back, which her role does not hold. That changes the demo
data, so the staff part passes once per fresh seed.

UI_LIVE overrides the UI address; CHROMIUM names a Chromium or Chrome binary.
Exits 1 on any failure or browser console error.
"""
import os, random, re, shutil, sys
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("UI_LIVE", "http://localhost:5173")
CHROME = os.environ.get("CHROMIUM") or shutil.which("chromium") or None
results = []
errors = []


def check(name, fn):
    try:
        fn()
        results.append(("ok", name))
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", f"{name}: {str(e).splitlines()[0][:200]}"))


learner = f"t{random.randint(10000, 99999)}"

def main(p):
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page()
    pg.on("console", lambda m: m.type == "error" and not re.search(r"status of (4\d\d)", m.text) and errors.append(m.text))
    pg.on("pageerror", lambda e: errors.append(str(e)))
    h1 = lambda: pg.locator("h1")
    msg = lambda: pg.locator("[role=status], [aria-live]").first

    pg.goto(BASE + "/")
    check("catalogue lists the three public courses from the API", lambda: (
        expect(h1()).to_have_text("Catalogue"),
        expect(pg.get_by_role("heading", name="Introduction to Signals")).to_be_visible(),
        expect(pg.get_by_role("heading", name="Python for Everyone")).to_be_visible(),
        expect(pg.get_by_role("heading", name="Data Structures")).to_be_visible(),
        expect(pg.get_by_text("Foundations of Machine Learning")).to_have_count(0)))
    check("header says live mode, no persona switcher", lambda: (
        expect(pg.get_by_text("Live mode: data comes from the API")).to_be_visible(),
        expect(pg.get_by_label("Prototype persona")).to_have_count(0)))
    check("search filters", lambda: (pg.get_by_label("Search courses").fill("python"),
        expect(pg.get_by_role("heading", name="Python for Everyone")).to_be_visible(),
        expect(pg.get_by_role("heading", name="Data Structures")).to_have_count(0)))

    pg.get_by_label("Search courses").fill("")
    pg.get_by_role("link", name="Open Introduction to Signals").click()
    check("course page: current run and archive", lambda: (
        expect(h1()).to_have_text("Introduction to Signals"),
        expect(pg.get_by_role("link", name="Jan 2027 batch")).to_be_visible(),
        expect(pg.get_by_role("link", name="Jul 2026 batch")).to_be_visible()))
    pg.get_by_role("link", name="Jan 2027 batch").click()
    check("run page as a visitor offers sign in", lambda: (
        expect(h1()).to_have_text("Introduction to Signals: Jan 2027 batch"),
        expect(pg.get_by_role("link", name="Sign in to enrol")).to_be_visible(),
        expect(pg.get_by_text("a3f-0b2-01")).to_be_visible()))
    pg.goto(BASE + "/runs/not-a-run")
    check("unknown run is 404", lambda: expect(h1()).to_have_text("404 not found"))
    pg.goto(BASE + "/courses/nope")
    check("unknown course is 404", lambda: expect(h1()).to_have_text("404 not found"))
    pg.goto(BASE + "/me")
    check("My learning as a visitor is 401", lambda: expect(h1()).to_have_text("401 unauthenticated"))

    # A new learner: first sign-in makes the User, then on-boarding.
    pg.goto(BASE + "/signin?next=/")
    pg.get_by_label("Or another name").fill("Bad Name")
    pg.get_by_role("button", name="Sign in", exact=True).click()
    check("sign in refuses a bad name, tied to the field", lambda: expect(pg.get_by_label("Or another name")).to_have_accessible_description(re.compile("lower-case")))
    pg.get_by_label("Or another name").fill(learner)
    pg.get_by_role("button", name="Sign in", exact=True).click()
    check("new user goes to on-boarding", lambda: (expect(h1()).to_have_text("On-boarding"), expect(pg.get_by_text(f"Signed in as")).to_be_visible()))
    pg.get_by_role("button", name="Finish on-boarding").click()
    check("on-boarding errors from the API are tied to fields", lambda: (
        expect(pg.get_by_label("Date of birth (YYYY-MM-DD)")).to_have_accessible_description(re.compile("Required")),
        expect(pg.get_by_text(re.compile("Consent to platform_use is required"))).to_be_visible()))
    pg.get_by_label("Date of birth (YYYY-MM-DD)").fill("2015-03-01")
    check("a minor is asked for a guardian and not offered marketing", lambda: (
        expect(pg.get_by_label("Guardian's email")).to_be_visible(),
        expect(pg.get_by_text(re.compile("Optional: I agree to marketing"))).to_have_count(0)))
    pg.get_by_label("Date of birth (YYYY-MM-DD)").fill("2000-03-01")
    pg.get_by_label(re.compile("Required: I agree to platform use")).check()
    pg.get_by_role("button", name="Finish on-boarding").click()
    check("on-boarding finishes and follows next", lambda: expect(h1()).to_have_text("Catalogue"))

    pg.goto(BASE + "/courses/python-basics")
    pg.get_by_role("link", name="Winter 2026").click()
    pg.get_by_role("link", name="Enrol in this run").click()
    check("enrol page", lambda: expect(h1()).to_have_text("Enrol: Winter 2026"))
    pg.get_by_role("button", name="Enrol", exact=True).click()
    check("enrolled, on the progress page", lambda: (expect(h1()).to_have_text("Progress: Winter 2026"), expect(pg.get_by_text("Status enrolled")).to_be_visible()))
    pg.get_by_role("button", name="Mark b71-001-01 done").click()
    check("progress PUT marks an item done", lambda: (expect(pg.get_by_text("b71-001-01: done")).to_be_visible(), expect(pg.get_by_text("1 of 3 items done")).to_be_visible()))

    pg.get_by_role("link", name="My learning").click()
    check("My learning lists the current enrolment", lambda: (expect(pg.get_by_role("heading", name="Current (1)")).to_be_visible(), expect(pg.get_by_text("1 of 3 done")).to_be_visible()))
    pg.get_by_role("button", name="Withdraw").click()
    check("withdraw moves it to Withdrawn", lambda: (expect(pg.get_by_role("heading", name="Withdrawn (1)")).to_be_visible(), expect(pg.get_by_role("heading", name="Current (0)")).to_be_visible()))

    pg.goto(BASE + "/runs/d0000000-0000-4000-8000-000000000003/enrol")
    pg.get_by_role("button", name="Enrol", exact=True).click()
    check("enrolling again reactivates and keeps progress", lambda: (expect(h1()).to_have_text("Progress: Winter 2026"), expect(pg.get_by_text("b71-001-01: done")).to_be_visible()))
    pg.goto(BASE + "/runs/d0000000-0000-4000-8000-000000000003/enrol")
    pg.get_by_role("button", name="Enrol", exact=True).click()
    check("a second enrol shows the API's 409 and opens the enrolment", lambda: expect(h1()).to_have_text("Progress: Winter 2026"))
    pg.get_by_role("button", name="Mark complete").click()
    check("mark complete", lambda: expect(pg.get_by_text("Status completed")).to_be_visible())
    pg.get_by_role("navigation", name="Main").get_by_role("link", name="My learning").click()
    done = pg.locator("section").filter(has=pg.get_by_role("heading", name=re.compile(r"^Completed")))
    check("the completed run is listed under Completed in My learning", lambda: (expect(done).to_contain_text("Winter 2026"), expect(pg.locator("section").filter(has=pg.get_by_role("heading", name=re.compile(r"^Current"))).get_by_text("Winter 2026")).to_have_count(0)))
    pg.goto(BASE + "/staff/runs")
    check("a learner is refused the staff runs page", lambda: expect(h1()).to_have_text("403 forbidden"))
    check("a learner has no Runs link", lambda: expect(pg.get_by_role("navigation", name="Main").get_by_role("link", name="Runs")).to_have_count(0))

    # Staff: priya is the author of the draft run d09-001 in the demo data.
    pg.get_by_role("button", name="Sign out").click()
    pg.goto(BASE + "/signin")
    pg.get_by_role("button", name=re.compile("^priya")).click()
    check("priya signs in to My learning", lambda: expect(h1()).to_have_text("My learning"))
    pg.get_by_role("navigation", name="Main").get_by_role("link", name="Runs").click()
    check("staff runs lists her draft run", lambda: (expect(h1()).to_have_text("Staff: runs"), expect(pg.get_by_role("link", name="Pilot")).to_be_visible()))
    pg.get_by_label("Filter by status").select_option("running")
    check("status filter asks the API", lambda: expect(pg.get_by_text("No run has that status.")).to_be_visible())
    pg.get_by_label("Filter by status").select_option("")
    pg.get_by_role("link", name="Pilot").click()
    check("manage page", lambda: (expect(h1()).to_have_text("Manage: Pilot"), expect(pg.get_by_role("heading", name="Status: draft")).to_be_visible()))
    pg.get_by_label("enrol opens at").fill("2027-02-01T09:00")
    pg.get_by_role("button", name="Save").click()
    check("a date without offset is refused on its field", lambda: expect(pg.get_by_label("enrol opens at")).to_have_accessible_description(re.compile("offset")))
    pg.get_by_label("enrol opens at").fill("")
    pg.get_by_label("Name").fill("Pilot batch")
    pg.get_by_label("Capacity (empty for no limit)").fill("40")
    pg.get_by_role("button", name="Save").click()
    check("PATCH with If-Match saves", lambda: (expect(h1()).to_have_text("Manage: Pilot batch"), expect(pg.get_by_label("Capacity (empty for no limit)")).to_have_value("40")))
    pg.get_by_role("button", name="Save").click()
    check("saving again with no change sends nothing", lambda: expect(pg.get_by_text("Nothing changed.")).to_be_visible())
    pg.get_by_role("button", name="Submit for approval").click()
    check("submit moves the run to submitted", lambda: expect(pg.get_by_role("heading", name="Status: submitted")).to_be_visible())
    check("an author is not offered approve or send back", lambda: (
        expect(pg.get_by_role("button", name="Approve")).to_have_count(0),
        expect(pg.get_by_role("button", name="Send back to draft")).to_have_count(0),
        expect(pg.get_by_text("No state action is open to you in this status.")).to_be_visible()))

    b.close()


with sync_playwright() as p:
    try:
        main(p)
    except Exception as e:  # noqa: BLE001
        results.append(('FAIL', 'stopped: ' + str(e).splitlines()[0][:200]))

for s, n in results:
    print(f"{s:4} {n}")
print(f"console errors: {errors if errors else 'none'}")
fails = [r for r in results if r[0] != "ok"]
print(f"{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails or errors else 0)
