# Names from the service (api final-api 9e9ca70, pgdb develop 4dcb2ec).
# Live mode, on a fresh database with the people of README.md, and `npm run dev:api`.
# Core's /users/lookup is blocked in the browser, so every name below must come from
# the forum service: `names` on a thread, `reported_post.author_name`, and the
# warnings on a new note. Python Playwright. Exits 1 on a failure.
import json, os, re, sys, urllib.request, uuid
from playwright.sync_api import sync_playwright, expect

B = os.getenv('FORUM_UI', 'http://localhost:5174')
F = os.getenv('FORUM_API', 'http://localhost:8092/forum/api/v1')
NISHA = 'a0000000-0000-4000-8000-0000000000a6'
RAVI = 'a0000000-0000-4000-8000-0000000000a2'
ok, bad = 0, []

def check(name, fn):
    global ok
    try:
        fn(); ok += 1; print('ok  ', name)
    except Exception as e:
        bad.append(name); print('FAIL', name, str(e).splitlines()[0][:200])

def api(m, p, who, body=None):
    h = {'Authorization': f'Bearer dev:{who}', 'Accept': 'application/json', 'Content-Type': 'application/json'}
    if m == 'POST': h['Idempotency-Key'] = str(uuid.uuid4())
    r = urllib.request.Request(F + p, method=m, headers=h, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(r) as x:
        return json.loads(x.read() or b'null')

# Ravi replies to Asha; Asha reports the reply.
d = api('POST', '/threads', 'asha', {'type': 'discussion', 'run': 'b71-001', 'title': 'Sets', 'body': 'Are sets ordered?'})
r = api('POST', f"/threads/{d['id']}/replies", 'ravi', {'body': 'No, use a list for order.', 'internal': False})
api('POST', '/threads', 'asha', {'type': 'post_report', 'run': 'b71-001', 'reason': 'other', 'title': 'Report: other', 'body': 'Not right.', 'target': {'kind': 'reply', 'id': r['id']}})

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    errs = []
    def page(who):
        c = b.new_context(viewport={'width': 1280, 'height': 900})
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/users/lookup', lambda route: route.abort())
        pg.goto(B + '/signin'); pg.get_by_label('Or another name').fill(who); pg.get_by_role('button', name='Sign in', exact=True).click()
        expect(pg.get_by_text(re.compile('Signed in as'))).to_be_visible()
        return pg

    # 1. A note with a reader who holds no staff role: the warning names him.
    pg = page('priya'); pg.goto(B + '/notes'); pg.get_by_role('button', name='New note').click()
    pg.get_by_label('Run (code)').fill('b71-001')
    for who in (NISHA, RAVI):
        pg.get_by_label('Add by user id').fill(who); pg.get_by_role('button', name='Add the person with this user id').click()
    expect(pg.get_by_role('list', name='Readers').get_by_role('listitem')).to_have_count(2)
    pg.get_by_label('Title').fill('Pace of week 3'); pg.get_by_label('Note', exact=True).fill('Week 3 felt fast.')
    pg.get_by_role('button', name='Save note').click()
    check('the note is saved with a warning', lambda: expect(pg.get_by_text(re.compile(r'Note NOT-2026-\d+ saved'))).to_be_visible())
    check('the warning names Ravi, not his id', lambda: (expect(pg.get_by_role('listitem').filter(has_text='Ravi holds no staff permission')).to_be_visible(), expect(pg.get_by_text(re.compile('user a0000000|User 0000a2'))).to_have_count(0)))

    # 2. The note's readers by name.
    pg.get_by_role('link', name='Open the note').click()
    expect(pg.get_by_role('heading', name='Pace of week 3')).to_be_visible()
    check('its readers are named', lambda: (expect(pg.locator('dd', has_text='Ravi')).to_be_visible(), expect(pg.locator('dd', has_text=re.compile('User 0000a[26]'))).to_have_count(0)))

    # 3. The reported reply's author, for the moderator.
    mod = page('meera'); mod.goto(B + '/queue'); mod.get_by_role('link', name='Report: other').first.click()
    check('the report names who wrote the reply', lambda: expect(mod.get_by_text(re.compile('Reported reply, written by Ravi'))).to_be_visible())

    check('no page errors', lambda: errs == [] or (_ for _ in ()).throw(AssertionError(errs)))
    b.close()

print(f'\n{ok} passed, {len(bad)} failed', bad)
sys.exit(1 if bad else 0)
