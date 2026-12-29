"""Live mode: the links from the platform to the forum UI (VITE_FORUM_UI_URL).

Needs Core with Asha enrolled in b71-001 (forum-people.sql of the forum UI),
this UI with `npm run dev:api` (5173) and the forum UI with `npm run dev:api` (5174).
"""
import os, re, sys
from playwright.sync_api import sync_playwright, expect
BASE = os.getenv("UI_BASE", "http://localhost:5173"); FORUM = os.getenv("FORUM_UI", "http://localhost:5174")
RUN = "d0000000-0000-4000-8000-000000000003"
passed = 0; failed = []; errs = []
def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print("ok  ", name)
    except Exception as e:
        failed.append(name); print("FAIL", name, str(e).splitlines()[0][:200])
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"]); pg = b.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/runs/" + RUN)
    check("visitor: Discussion link to the forum", lambda: expect(pg.get_by_role("link", name="Discussion", exact=True)).to_have_attribute("href", FORUM + "/runs/b71-001/discussions"))
    check("visitor: footer grievance link to the forum", lambda: expect(pg.get_by_role("contentinfo").get_by_role("link", name="Complain to the Grievance Officer")).to_have_attribute("href", FORUM + "/grievances/new"))
    pg.goto(BASE + "/signin"); pg.get_by_label("Or another name").fill("asha"); pg.get_by_role("button", name="Sign in", exact=True).click(); pg.wait_for_timeout(1200)
    check("account menu has the grievance link", lambda: expect(pg.get_by_role("banner").get_by_role("link", name="Complain to the Grievance Officer")).to_have_attribute("href", FORUM + "/grievances/new"))
    pg.goto(BASE + f"/runs/{RUN}/items/b71-001-02")
    check("lesson: Report a problem link with run and item", lambda: expect(pg.get_by_role("link", name="Report a problem with this item")).to_have_attribute("href", FORUM + "/report-problem?run=b71-001&item=b71-001-02"))
    pg.get_by_role("link", name="Report a problem with this item").click(); pg.wait_for_url(re.compile(re.escape(FORUM)))
    check("the link opens the forum's report form", lambda: expect(pg.get_by_role("heading", name="Report a problem with a lesson")).to_be_visible())
    pg.goto(BASE + "/runs/" + RUN); pg.get_by_role("link", name="Discussion", exact=True).click(); pg.wait_for_url(FORUM + "/runs/b71-001/discussions")
    # The forum keeps its own sign-in, so a first visit asks for it.
    check("Discussion opens the Run's discussions in the forum", lambda: expect(pg.get_by_text(re.compile("Python for Everyone|Sign in to use the forum")).first).to_be_visible())
    check("no page errors", lambda: (_ for _ in ()).throw(AssertionError(errs[:3])) if errs else None)
    b.close()
print(f"\n{passed} passed, {len(failed)} failed"); [print(" -", x) for x in failed]
sys.exit(1 if failed else 0)
