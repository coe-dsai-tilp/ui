"""Edge cases for live mode, against a real Core API (43 checks).

Needs a freshly seeded API (see live-check.py) and `npm run dev:api`, and a
platform admin "boss", made after the seed with pgdb's bootstrap script:

    psql "$DATABASE_URL" -v oidc_subject='dev|boss' -v email=boss@example.ac.in \
      -f ../pgdb/src/core/bootstrap/platform_admin.sql

Covers: the open-redirect guard after sign-in, reload and sign-out, draft and
closed runs, the enrolment window, items not open yet, completing with every
item, a full run (capacity 2), a minor, the platform admin's take down and
restore, a course moderator's approve (refused without a revision), a stale
save (412), screens not connected in live mode, a suspended user, and a token
the API rejects. It changes the demo data, so run it on its own fresh seed.

UI_LIVE and API_URL override the addresses; CHROMIUM names a Chromium binary.
Exits 1 on any failure or browser console error.
"""
import os, random, re, shutil, sys
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("UI_LIVE", "http://localhost:5173")
API_URL = os.environ.get("API_URL", "http://localhost:8080/api/v1")
CHROME = os.environ.get("CHROMIUM") or shutil.which("chromium") or None
results, errors = [], []
# Names are unique per run, so a rerun never meets a User from an earlier one.
SFX = str(random.randint(10000, 99999))
N = {k: f"{k}{SFX}" for k in ["ea", "eb", "ec", "minor", "mod"]}
PY = "d0000000-0000-4000-8000-000000000003"   # python-basics Winter 2026: running, capacity 2
DS = "d0000000-0000-4000-8000-000000000004"   # data-structures Spring 2027: scheduled, enrolment not open
DRAFT = "d0000000-0000-4000-8000-000000000005"
CLOSED = "d0000000-0000-4000-8000-000000000002"


import json, urllib.request
ONBOARD = {"date_of_birth": "1985-01-01", "consents": [{"purpose": "platform_use", "action": "grant",
    "notice_version": "https://github.com/coe-dsai-tilp/commons/blob/demo/notices/platform.md",
    "notice_sha256": "1f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a7988"}]}


def api(who, method, path, body=None, ok=(200, 201)):
    req = urllib.request.Request(API_URL + path, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer dev:{who}", **({"Content-Type": "application/json"} if body is not None else {})})
    try:
        with urllib.request.urlopen(req) as r:
            if r.status not in ok:
                raise RuntimeError(f"setup {method} {path} as {who}: {r.status}")
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"setup {method} {path} as {who}: {e.code} {e.read().decode()[:200]}") from None


def check(name, fn):
    try:
        fn(); results.append(("ok", name))
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", f"{name}: {str(e).splitlines()[0][:220]}"))


def main(p):
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context()
    pg = ctx.new_page()
    pg.on("console", lambda m: m.type == "error" and not re.search(r"status of (4\d\d)|ERR_CONNECTION_REFUSED", m.text) and errors.append(m.text))
    pg.on("pageerror", lambda e: errors.append(str(e)))
    h1 = lambda: pg.locator("h1")

    def sign_in(name, dob="1999-01-01", minor_guardian=None):
        pg.goto(BASE + "/signin")
        pg.get_by_label("Or another name").fill(name)
        pg.get_by_role("button", name="Sign in", exact=True).click()
        pg.wait_for_url(re.compile(r"/(me|onboarding)(\?|$)"))
        expect(pg.get_by_role("button", name="Sign out")).to_be_visible()
        if "/onboarding" in pg.url:
            pg.get_by_label("Date of birth (YYYY-MM-DD)").fill(dob)
            if minor_guardian:
                pg.get_by_label("Guardian's email").fill(minor_guardian)
            pg.get_by_label(re.compile("Required: I agree")).check()
            pg.get_by_role("button", name="Finish on-boarding").click()
            pg.wait_for_url(re.compile(r"/me$"))

    def sign_out():
        if pg.get_by_role("button", name="Sign out").count():
            pg.get_by_role("button", name="Sign out").click()
            expect(pg.get_by_role("navigation", name="Account").get_by_role("link", name="Sign in")).to_be_visible()

    # Open redirect: only a local path is followed after sign-in.
    pg.goto(BASE + "/signin?next=//example.com/x")
    pg.get_by_role("button", name=re.compile("^priya")).click()
    check("next=//example.com is not followed", lambda: (expect(h1()).to_have_text("My learning"), expect(pg).to_have_url(re.compile(r"^http://localhost:5173/me$"))))
    pg.reload()
    check("the session survives a reload", lambda: expect(pg.get_by_text("Signed in as")).to_be_visible())
    sign_out()
    pg.goto(BASE + "/me")
    check("after sign out, My learning is 401", lambda: expect(h1()).to_have_text("401 unauthenticated"))

    # Visibility.
    pg.goto(BASE + f"/runs/{DRAFT}")
    check("a draft run is 404 to a visitor", lambda: expect(h1()).to_have_text("404 not found"))
    sign_in(N["ea"])
    pg.goto(BASE + f"/runs/{CLOSED}")
    check("a closed run says it takes no enrolments", lambda: expect(pg.get_by_text("not taking enrolments (closed)")).to_be_visible())

    # Enrolment window not open: the API's problem is shown.
    pg.goto(BASE + f"/runs/{DS}/enrol")
    pg.get_by_role("button", name="Enrol", exact=True).click()
    check("enrolment before the window opens shows the API's refusal", lambda: expect(pg.get_by_text("409 Enrolment is closed: This run is not taking enrolments now.")).to_be_visible())

    # Progress on an item not open yet: the API says when it opens.
    pg.goto(BASE + "/runs/d0000000-0000-4000-8000-000000000001/enrol")
    pg.get_by_role("button", name="Enrol", exact=True).click()
    expect(h1()).to_have_text("Progress: Jan 2027 batch")
    def unavailable_progress():
        expect(pg.get_by_role("button", name="Mark a3f-0b2-01 done")).to_be_disabled()
        expect(pg.get_by_role("button", name="Mark a3f-0b2-01 done").locator("..").get_by_text(re.compile(r"Opens |not yet available"))).to_be_visible()
        # Keep the server-side negative test; the UI no longer sends this invalid click.
        enrolment_id = pg.url.rstrip("/").split("/")[-1]
        req = urllib.request.Request(API_URL + f"/enrolments/{enrolment_id}/progress/a3f-0b2-01",
            method="PUT", data=b'{"state":"done"}',
            headers={"Authorization": f"Bearer dev:{N['ea']}", "Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req)
            raise AssertionError("Server unexpectedly accepted unavailable progress")
        except urllib.error.HTTPError as e:
            assert e.code == 403, f"Expected 403; got {e.code}"
            assert json.loads(e.read())["type"].endswith("/not-yet-available")
    check("unavailable progress is disabled in UI and API independently returns 403", unavailable_progress)

    # Complete with every item marked done.
    pg.goto(BASE + f"/runs/{PY}/enrol")
    pg.get_by_role("button", name="Enrol", exact=True).click()
    expect(h1()).to_have_text("Progress: Winter 2026")
    pg.get_by_label(re.compile("Also mark the 3 unfinished")).check()
    pg.get_by_role("button", name="Mark complete").click()
    check("complete with mark_items_done marks all 3", lambda: (expect(pg.get_by_text("Status completed")).to_be_visible(), expect(pg.get_by_text("3 of 3 items done")).to_be_visible()))
    pg.get_by_role("link", name="My learning").click()
    check("completed shows under Completed", lambda: expect(pg.get_by_role("heading", name="Completed (1)")).to_be_visible())

    # Capacity 2: edge1 holds one seat, edge2 the second, edge3 is refused.
    sign_out(); sign_in(N["eb"])
    pg.goto(BASE + f"/runs/{PY}/enrol"); pg.get_by_role("button", name="Enrol", exact=True).click()
    check("second seat taken", lambda: expect(h1()).to_have_text("Progress: Winter 2026"))
    sign_out(); sign_in(N["ec"])
    pg.goto(BASE + f"/runs/{PY}/enrol"); pg.get_by_role("button", name="Enrol", exact=True).click()
    check("a full run shows the API's 409", lambda: (expect(pg.get_by_text(re.compile(r"^409 "))).to_be_visible(), expect(h1()).to_have_text("Enrol: Winter 2026")))

    # A minor: guardian email, then the enrol page notes the guardian.
    sign_out(); sign_in(N["minor"], dob="2014-06-01", minor_guardian="parent@example.ac.in")
    pg.goto(BASE + "/runs/d0000000-0000-4000-8000-000000000001/enrol")
    check("a minor sees the guardian note", lambda: expect(pg.get_by_text("You are under 18")).to_be_visible())

    # Platform admin (bootstrap): take down and restore only, no run settings.
    sign_out(); sign_in("boss", dob="1980-01-01")
    check("the platform admin gets the Runs link (run.takedown)", lambda: expect(pg.get_by_role("navigation", name="Main").get_by_role("link", name="Runs")).to_be_visible())
    pg.goto(BASE + f"/staff/runs/{DRAFT}")
    check("the admin is offered no approve and no settings on a draft", lambda: (
        expect(h1()).to_have_text("Manage: Pilot"),
        expect(pg.get_by_role("button", name="Approve")).to_have_count(0),
        expect(pg.get_by_role("heading", name="Settings")).to_have_count(0)))
    pg.goto(BASE + f"/staff/runs/{PY}")
    pg.get_by_role("button", name="Take down").click()
    check("take down without a reason is refused on the field", lambda: expect(pg.get_by_label(re.compile("^Reason"))).to_have_accessible_description(re.compile("reason is required")))
    pg.get_by_label(re.compile("^Reason")).fill("Checking the take-down flow")
    pg.get_by_role("button", name="Take down").click()
    check("take down suspends the run", lambda: expect(pg.get_by_role("heading", name="Status: suspended")).to_be_visible())
    pg.get_by_label(re.compile("^Reason")).fill("Check done")
    pg.get_by_role("button", name="Restore").click()
    check("restore brings it back to running", lambda: expect(pg.get_by_role("heading", name="Status: running")).to_be_visible())

    # A course moderator: org_admin of the ML course's org, granted by the API.
    api(N["mod"], "GET", "/users/me")
    api(N["mod"], "POST", "/users/me/onboarding", ONBOARD)
    mod_id = api(N["mod"], "GET", "/users/me")["id"]
    api("boss", "POST", "/role-grants", {"user": mod_id, "roles": ["org_admin"], "scope": {"type": "org", "id": "0e000000-0000-4000-8000-000000000002"}})
    sign_out(); sign_in(N["mod"])
    pg.goto(BASE + f"/staff/runs/{DRAFT}")
    check("the moderator is offered submit and approve, and settings", lambda: (
        expect(pg.get_by_role("button", name="Submit for approval")).to_be_visible(),
        expect(pg.get_by_role("button", name="Approve")).to_be_visible(),
        expect(pg.get_by_role("heading", name="Settings")).to_be_visible()))
    pg.get_by_role("button", name="Approve").click()
    check("approving a run with no revision shows the API's 409", lambda: (expect(pg.get_by_text(re.compile(r"^409 "))).to_be_visible(), expect(pg.get_by_role("heading", name="Status: draft")).to_be_visible()))

    # 412: a second tab saves first; this tab's save is refused and reloads.
    other = ctx.new_page()
    # The sign-in lives in sessionStorage, per tab, so the second tab signs in too.
    other.goto(BASE + f"/signin?next=/staff/runs/{DRAFT}")
    other.get_by_label("Or another name").fill(N["mod"])
    other.get_by_role("button", name="Sign in", exact=True).click()
    expect(other.locator("h1")).to_have_text("Manage: Pilot")
    other.get_by_label("Name").fill("Pilot from tab two")
    other.get_by_role("button", name="Save").click()
    expect(other.locator("h1")).to_have_text("Manage: Pilot from tab two")
    pg.get_by_label("Capacity (empty for no limit)").fill("7")
    pg.get_by_role("button", name="Save").click()
    check("a stale save gets 412 and the page reloads the newer run", lambda: (expect(pg.get_by_text(re.compile(r"^412 "))).to_be_visible(), expect(h1()).to_have_text("Manage: Pilot from tab two")))
    pg.get_by_label("Capacity (empty for no limit)").fill("7")
    pg.get_by_role("button", name="Save").click()
    check("saving again after the reload works", lambda: expect(pg.get_by_label("Capacity (empty for no limit)")).to_have_value("7"))
    other.close()

    # Every connected screen shows, not "Not connected" (learner screens, then the moderator's).
    enr = api(N["ea"], "GET", "/users/me/enrolments")["items"][0]["id"]
    sign_out(); sign_in(N["ea"])
    for path in ["/", "/signin", "/onboarding", "/courses/python-basics", f"/runs/{PY}", f"/runs/{PY}/enrol", "/me", f"/me/enrolments/{enr}", "/me/notices", "/me/profile", "/me/privacy"]:
        pg.goto(BASE + path)
        check(f"{path} is connected in live mode", lambda: (expect(pg.locator("main")).not_to_contain_text("Loading"), expect(h1()).not_to_have_text("Not connected in live mode"), expect(h1()).not_to_have_text(re.compile("^40[134]"))))
    sign_out(); sign_in(N["mod"])
    for path in ["/staff/runs", f"/staff/runs/{DRAFT}", f"/staff/runs/{DRAFT}/revisions"]:
        pg.goto(BASE + path)
        check(f"{path} is connected in live mode", lambda: (expect(h1()).not_to_have_text("Not connected in live mode"), expect(h1()).to_have_text(re.compile("^(Staff: runs|Manage: |Revisions: )"))))

    # 401 in the middle of a session: the token stops working without a reload.
    sign_out(); sign_in(N["ea"])
    pg.goto(BASE + "/")
    expect(pg.get_by_role("navigation", name="Main").get_by_role("link", name="My learning")).to_be_visible()
    pg.evaluate("sessionStorage.setItem('api-token', 'not-a-token')")
    pg.get_by_role("navigation", name="Main").get_by_role("link", name="My learning").click()
    check("a 401 mid-session clears the session: the page turns to 401, the header to Sign in", lambda: (
        expect(h1()).to_have_text("401 unauthenticated"),
        expect(pg.get_by_role("navigation", name="Account").get_by_role("link", name="Sign in")).to_be_visible(),
        expect(pg.get_by_role("alert")).to_contain_text("did not accept your sign-in")))
    def dropped():
        assert pg.evaluate("sessionStorage.getItem('api-token')") is None, "token still stored"
    check("the rejected token is dropped from storage", dropped)
    pg.get_by_role("navigation", name="Account").get_by_role("link", name="Sign in").click()
    pg.get_by_label("Or another name").fill(N["ea"])
    pg.get_by_role("button", name="Sign in", exact=True).click()
    check("the user can sign in again after the 401", lambda: (expect(h1()).to_have_text("My learning"), expect(pg.get_by_role("alert")).to_have_count(0)))

    # Out-of-scope screens say they are not connected, instead of stub data.
    for path in ["/admin/incidents", "/verify"]:
        pg.goto(BASE + path)
        check(f"{path} is not connected in live mode", lambda: expect(h1()).to_have_text("Not connected in live mode"))
    pg.goto(BASE + "/no/such/page")
    check("an unknown path still gets the 404 page", lambda: expect(h1()).to_have_text("404"))

    # A suspended learner (suspended by the platform admin through the API).
    sus_id = api(N["ec"], "GET", "/users/me")["id"]
    api("boss", "POST", f"/users/{sus_id}/suspend", {"reason": "Checking the suspended view"})
    sign_out(); sign_in(N["ec"])
    check("a suspended user sees the 403 on My learning and (suspended) in the header", lambda: (
        expect(h1()).to_have_text("403 user-suspended"),
        expect(pg.get_by_text(re.compile(r"\(suspended\)"))).to_be_visible()))
    check("a suspended user has no My learning link", lambda: expect(pg.get_by_role("navigation", name="Main").get_by_role("link", name="My learning")).to_have_count(0))

    # A token the API rejects: an error once, then signed out.
    sign_out()
    pg.evaluate("sessionStorage.setItem('api-token', 'not-a-token')")
    pg.goto(BASE + "/")
    check("a rejected token shows the API's 401 in the header", lambda: (expect(pg.get_by_role("alert")).to_contain_text("did not accept your sign-in"), expect(pg.get_by_role("alert")).to_contain_text("401")))
    pg.reload()
    check("after a rejected token the next load is signed out, with no error", lambda: (
        expect(pg.get_by_role("link", name="Sign in")).to_be_visible(),
        expect(pg.get_by_role("alert")).to_have_count(0)))

    # The API is down: a clear message, no crash.
    b.close()


with sync_playwright() as p:
    try:
        main(p)
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", "stopped: " + str(e).splitlines()[0][:220]))
for s, n in results:
    print(f"{s:4} {n}")
print("console errors:", errors or "none")
f = [r for r in results if r[0] != "ok"]
print(f"{len(results) - len(f)}/{len(results)} passed")
sys.exit(1 if f or errors else 0)
