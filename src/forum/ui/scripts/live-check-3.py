# More live edge cases (29 Dec): a platform admin's note with no Run and a reader
# found by email; a bad appeal link; the new pages for a visitor; a suspended
# learner, who keeps only their grievances and their own warnings. Run after
# live-check-2.py on the same database (it needs Ravi's overturned warning).
# The platform admin is the bootstrap one: fresh.sh, or the platform_admin.sql
# of pgdb with oidc_subject dev|boss.
import re, os, json, uuid, urllib.request, urllib.error
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174')
CORE = os.getenv('CORE_API', 'http://localhost:8080/api/v1')
RAVI = 'a0000000-0000-4000-8000-0000000000a2'
passed = 0; failed = []; errs = []
def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print('ok  ', name)
    except Exception as e:
        failed.append(name); print('FAIL', name, str(e).splitlines()[0][:200])
def core(who, method, path, body=None):
    h = {'Authorization': f'Bearer dev:{who}', 'Content-Type': 'application/json', 'Idempotency-Key': str(uuid.uuid4())}
    r = urllib.request.Request(CORE + path, method=method, headers=h, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(r) as x: return json.loads(x.read() or b'null')
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)))
    def signin(who):
        pg.goto(B + '/signin'); pg.get_by_label('Or another name').fill(who); pg.get_by_role('button', name='Sign in', exact=True).click()
        expect(pg.get_by_text(re.compile('Signed in as'))).to_be_visible()

    for path in ['/infractions', '/notes', '/grievances/new?infraction=x']:
        pg.goto(B + path)
        check(f'visitor on {path}: asked to sign in', lambda: expect(pg.get_by_text('Sign in to use the forum.')).to_be_visible())

    # A platform admin: note.create anywhere, user.read for email search and names.
    signin('boss')
    if '/onboarding' in pg.url or pg.get_by_text(re.compile('on-boarding', re.I)).count():
        pass
    pg.goto(B + '/notes'); pg.get_by_role('button', name='New note').click()
    pg.get_by_label('Add by email').fill('nisha@example.ac.in'); pg.get_by_role('button', name='Add the person with this email').click()
    check('admin finds a reader by email, shown by name', lambda: expect(pg.get_by_role('list', name='Readers')).to_contain_text('Nisha (author)'))
    pg.get_by_label('Title').fill('Platform note'); pg.get_by_label('Note', exact=True).fill('No Run.'); pg.get_by_role('button', name='Save note').click()
    check('a platform note with no Run is saved', lambda: (pg.wait_for_url(re.compile('/threads/NOT-')), expect(pg.get_by_role('heading', name='Platform note')).to_be_visible(), expect(pg.locator('dd', has_text='Nisha (author)')).to_be_visible()))
    pg.goto(B + '/infractions'); pg.get_by_role('button', name='Overturned').click()
    check('admin sees the overturned warning under Overturned', lambda: expect(pg.get_by_role('heading', name='Ravi')).to_be_visible())
    pg.get_by_role('button', name='Active').click()
    check('and not under Active', lambda: expect(pg.get_by_text('No infractions here.')).to_be_visible())

    signin('ravi'); pg.goto(B + '/grievances/new?infraction=' + str(uuid.uuid4()))
    check('an appeal link to no infraction says so and sends nothing', lambda: (expect(pg.get_by_role('alert')).to_contain_text('Not found'), expect(pg.get_by_role('button', name='Send appeal')).to_be_disabled()))

    # Suspend Ravi in Core: the forum keeps only grievances for him.
    core('boss', 'POST', f'/users/{RAVI}/suspend', {'reason': 'Checking the forum for suspended users'})
    signin('ravi'); pg.goto(B + '/')
    check('a suspended learner is told what is left', lambda: expect(pg.get_by_text('Your account is suspended. You can still file and follow your own grievances.').first).to_be_visible())
    pg.goto(B + '/me')
    check('My threads still lists his own grievance (the appeal)', lambda: expect(pg.get_by_role('button', name=re.compile(r'Grievances \(1\)'))).to_be_visible())
    check('and his own warnings', lambda: expect(pg.get_by_role('heading', name='Warnings on your account')).to_be_visible())
    pg.goto(B + '/grievances/new'); pg.get_by_label('Title').fill('Suspended by mistake'); pg.get_by_label('What happened').fill('I think my account was suspended by mistake.')
    pg.get_by_role('button', name='Send complaint').click()
    check('a suspended learner can still file a grievance', lambda: (pg.wait_for_url(re.compile('/threads/GRV-')), expect(pg.get_by_text('Only you and the Grievance Officer see this complaint.')).to_be_visible()))
    pg.goto(B + '/runs/b71-001/discussions')
    check('but discussions are refused with plain words', lambda: expect(pg.get_by_role('main').get_by_text(re.compile('suspended'))).to_be_visible())
    core('boss', 'POST', f'/users/{RAVI}/unsuspend', {'reason': 'Check done'})
    # Core's rejection note (api c2c1aca): Core must run with FORUM_URL and
    # FORUM_CALLBACK_TOKEN. A rejected Run gives its authors a note about it.
    ON = {"date_of_birth": "1985-01-01", "consents": [{"purpose": "platform_use", "action": "grant", "notice_version": "https://github.com/coe-dsai-tilp/commons/blob/demo/notices/platform.md", "notice_sha256": "1f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a79881f2e3d4c5b6a7988"}]}
    DRAFT = 'd0000000-0000-4000-8000-000000000005'
    try:
        core('rejector', 'GET', '/users/me'); core('rejector', 'POST', '/users/me/onboarding', ON)
        rid = core('rejector', 'GET', '/users/me')['id']
        core('boss', 'POST', '/role-grants', {'user': rid, 'roles': ['org_admin'], 'scope': {'type': 'org', 'id': '0e000000-0000-4000-8000-000000000002'}})
        core('rejector', 'POST', f'/runs/{DRAFT}/submit'); core('rejector', 'POST', f'/runs/{DRAFT}/reject', {'reason': 'Week 2 has no captions'})
        signin('priya'); pg.goto(B + '/notes')
        check('the Run\'s author gets Core\'s rejection note', lambda: expect(pg.get_by_role('link', name='Run rejected: d09-001')).to_be_visible())
        pg.get_by_role('link', name='Run rejected: d09-001').click()
        check('it says "About this Run" and gives the reason', lambda: (expect(pg.get_by_text('About this Run')).to_be_visible(), expect(pg.get_by_text(re.compile('Reason: Week 2 has no captions'))).to_be_visible()))
    except urllib.error.HTTPError as e:
        failed.append('rejection note setup'); print('FAIL rejection note setup', e.code, e.read()[:200])
    check('no page errors', lambda: (not errs) or (_ for _ in ()).throw(AssertionError(errs[:3])))
print(passed, 'passed,', len(failed), 'failed', failed)
