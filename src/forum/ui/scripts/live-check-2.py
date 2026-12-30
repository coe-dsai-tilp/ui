# Live checks of the parts added on 29 Dec: per-reply can and ETag (edit, hide,
# remove, a stale version), the names in the history, the reported post, the
# reason of a report, infractions (record, appeal, overturn), and an internal
# note's readers. Same setup as live-check.py, on a fresh database, with the
# people of README.md ("Live mode", demo people). Python Playwright.
import re, os, json, urllib.request
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174')
CORE = os.getenv('CORE_API', 'http://localhost:8080/api/v1')
NISHA = 'a0000000-0000-4000-8000-0000000000a6'
RAVI = 'a0000000-0000-4000-8000-0000000000a2'
passed = 0; failed = []; errs = []

def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print('ok  ', name)
    except Exception as e:
        failed.append(name); print('FAIL', name, str(e).splitlines()[0][:200])

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    c = b.new_context(viewport={'width': 1280, 'height': 900}); pg = c.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def signin(who, page=None):
        page = page or pg
        page.goto(B + '/signin'); page.get_by_label('Or another name').fill(who); page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.get_by_text(re.compile('Signed in as'))).to_be_visible()
    said = lambda text: expect(pg.get_by_text(text).first).to_be_visible()

    # A discussion with a reply by Ravi.
    signin('asha'); pg.goto(B + '/runs/b71-001/discussions'); pg.get_by_role('button', name='New discussion').click()
    pg.get_by_label('Title').fill('Loops in week 2'); pg.get_by_label('Message').fill('How does range work?'); pg.get_by_role('button', name='Post', exact=True).click()
    pg.wait_for_url(re.compile(r'/threads/DIS-')); expect(pg.get_by_role('heading', name='Loops in week 2')).to_be_visible(); ref = pg.url.rsplit('/', 1)[1]
    signin('ravi'); pg.goto(B + '/threads/' + ref)
    pg.get_by_label('Your reply').fill('Only a fool asks this.'); pg.get_by_role('button', name='Post reply').click(); said('Reply posted.')
    reply = lambda: pg.get_by_role('article', name='Reply by Ravi')

    # 1. Edit one's own reply (can.edit and the reply's ETag).
    check('the writer sees Edit on their own reply', lambda: expect(reply().get_by_role('button', name='Edit')).to_be_visible())
    reply().get_by_role('button', name='Edit').click(); pg.get_by_label('Edit your reply').fill('')
    pg.get_by_role('button', name='Save reply').click()
    check('an empty edit is refused on the field', lambda: expect(pg.get_by_text('Error: Write the reply.')).to_be_visible())
    pg.get_by_label('Edit your reply').fill('Use range(n) to count from 0.'); pg.get_by_role('button', name='Save reply').click()
    check('the edit is saved by the service', lambda: (said('Reply saved.'), expect(reply()).to_contain_text('Use range(n) to count from 0.'), expect(reply()).to_contain_text('edited')))
    signin('asha'); pg.goto(B + '/threads/' + ref)
    check('another learner gets no Edit and no Hide on it', lambda: (expect(reply()).to_be_visible(), expect(reply().get_by_role('button', name='Edit')).to_have_count(0), expect(reply().get_by_role('button', name='Hide')).to_have_count(0)))

    # 2. A report needs a reason; the moderator sees the reported post and its writer.
    reply().get_by_role('button', name='Report this post').click(); pg.get_by_label('Reason').select_option('privacy')
    pg.get_by_role('button', name='Send report').click(); said(re.compile('Report sent'))
    signin('meera'); pg.goto(B + '/queue'); pg.get_by_role('link', name='Report: privacy').click()
    pg.wait_for_url(re.compile(r'/threads/RPT-')); rpt = pg.url.rsplit('/', 1)[1]
    check('the report carries its reason (title)', lambda: expect(pg.get_by_role('heading', name='Report: privacy')).to_be_visible())
    check('the moderator sees the reported reply and who wrote it', lambda: (expect(pg.get_by_text(re.compile('Reported reply, written by'))).to_be_visible(), expect(pg.locator('blockquote')).to_contain_text('Use range(n) to count from 0.')))
    pg.get_by_role('button', name='Assign to me').click(); said('Assigned to you.')
    check('the history names the assignee (names from /events)', lambda: expect(pg.get_by_role('listitem').filter(has_text='assigned it to Meera (moderator)')).to_be_visible())

    # 3. Record an infraction against the writer.
    pg.get_by_role('button', name='Record an infraction').click(); pg.get_by_role('button', name='Record infraction').click()
    check('an infraction needs its text', lambda: expect(pg.get_by_text('Error: Say what the warning is for. The person sees it.')).to_be_visible())
    pg.get_by_label('Reason').select_option('abuse'); pg.get_by_label('What it is for').fill('Calling a question foolish breaks the rule on respect.')
    pg.get_by_role('button', name='Record infraction').click()
    check('the infraction is recorded and shown on the report', lambda: (said(re.compile(r'Infraction INF-\d{4}-\d{6} recorded\. Ravi gets a Notice')), expect(pg.get_by_text(re.compile(r'INF-\d{4}-\d{6}')).first).to_be_visible()))
    inf = re.search(r'INF-\d{4}-\d{6}', pg.locator('main').inner_text()).group(0)
    check('no second infraction is offered while one from this report is active', lambda: (expect(pg.get_by_role('button', name='Record an infraction')).to_have_count(0), expect(pg.get_by_text(re.compile('An infraction from this report is active'))).to_be_visible()))
    pg.goto(B + '/infractions')
    check('Infractions lists it for the moderator', lambda: (expect(pg.get_by_role('link', name='Infractions')).to_be_visible(), expect(pg.get_by_text(inf)).to_be_visible(), expect(pg.get_by_role('heading', name='Ravi')).to_be_visible()))
    signin('asha'); pg.goto(B + '/infractions')
    check('a learner gets no Infractions link and a plain message', lambda: (expect(pg.get_by_role('navigation', name='Main').get_by_role('link', name='Infractions')).to_have_count(0), expect(pg.get_by_text(re.compile('Only forum moderators and platform admins see infractions'))).to_be_visible()))
    signin('asha'); pg.goto(B + '/threads/' + rpt)
    check('the reporter sees no infraction form and not the reported text', lambda: (expect(pg.get_by_role('button', name='Record an infraction')).to_have_count(0), expect(pg.get_by_text('Only the moderators see the reported post.')).to_be_visible()))

    # 4. The writer sees the warning and appeals it.
    signin('ravi'); pg.goto(B + '/me')
    check('the writer sees the warning on My threads', lambda: (expect(pg.get_by_role('heading', name='Warnings on your account')).to_be_visible(), expect(pg.get_by_text(inf)).to_be_visible()))
    pg.get_by_role('link', name='Appeal this warning').click()
    check('the appeal form shows the warning', lambda: (expect(pg.get_by_role('heading', name='Appeal a warning')).to_be_visible(), expect(pg.get_by_text('You are appealing')).to_be_visible()))
    pg.get_by_label('What happened').fill('I was explaining range, not insulting anyone.'); pg.get_by_role('button', name='Send appeal').click()
    pg.wait_for_url(re.compile(r'/threads/GRV-')); expect(pg.get_by_text('Appeal against an infraction')).to_be_visible(); grv = pg.url.rsplit('/', 1)[1]
    check('the appeal is a grievance that names the infraction', lambda: (expect(pg.get_by_text(inf).first).to_be_visible(), expect(pg.get_by_role('heading', name=f'Appeal against {inf}')).to_be_visible()))
    pg.goto(B + '/me')
    check('My threads links the open appeal instead of a second one', lambda: (expect(pg.get_by_role('link', name=grv)).to_be_visible(), expect(pg.get_by_role('link', name='Appeal this warning')).to_have_count(0)))
    infid = pg.evaluate("async () => { const r = await fetch('http://localhost:8092/forum/api/v1/infractions', {headers: {Authorization: 'Bearer ' + sessionStorage.getItem('forum-token')}}); return (await r.json()).items[0].id }")
    pg.goto(B + f'/grievances/new?infraction={infid}'); pg.get_by_label('What happened').fill('again'); pg.get_by_role('button', name='Send appeal').click()
    check('a second appeal is refused with the service words', lambda: expect(pg.get_by_text('This infraction already has an open appeal.')).to_be_visible())

    # 5. Who recorded it cannot see the appeal; the officer overturns it.
    signin('meera'); pg.goto(B + '/threads/' + grv)
    check('who recorded the infraction cannot see the appeal', lambda: expect(pg.get_by_text('Not found. The thread does not exist, or you may not see it.')).to_be_visible())
    signin('gopal'); pg.goto(B + '/threads/' + grv)
    check('the officer sees the warning in the appeal', lambda: expect(pg.get_by_text('Calling a question foolish breaks the rule on respect.')).to_be_visible())
    pg.get_by_role('button', name='Overturn the infraction').click()
    check('overturning asks to confirm first', lambda: expect(pg.get_by_role('button', name='Yes, overturn it')).to_be_visible())
    pg.get_by_role('button', name='Yes, overturn it').click()
    check('the officer overturns it (If-Match from GET)', lambda: (said(f'Infraction {inf} overturned.'), expect(pg.get_by_text(re.compile('Overturned'))).to_be_visible(), expect(pg.get_by_role('button', name='Overturn the infraction')).to_have_count(0)))
    signin('ravi'); pg.goto(B + '/me')
    check('the writer now sees it overturned, with no Appeal link', lambda: (expect(pg.locator('section', has_text='Warnings on your account').get_by_text('Overturned')).to_be_visible(), expect(pg.get_by_role('link', name='Appeal this warning')).to_have_count(0)))
    pg.goto(B + f'/grievances/new?infraction={infid}')
    check('an overturned warning cannot be appealed', lambda: (expect(pg.get_by_text(re.compile('already overturned'))).to_be_visible(), expect(pg.get_by_role('button', name='Send appeal')).to_be_disabled()))

    # 6. Hide and remove use the reply's own ETag; a stale one gives 412 and a reload.
    signin('meera'); pg.goto(B + '/threads/' + ref)
    # The sign-in token is per tab (sessionStorage), so the second tab signs in too.
    other = c.new_page(); signin('meera', other); other.goto(B + '/threads/' + ref); expect(other.get_by_role('article', name='Reply by Ravi')).to_be_visible()
    reply().get_by_role('button', name='Hide').click(); said('Reply hidden.')
    other.get_by_role('article', name='Reply by Ravi').get_by_role('button', name='Remove').click()
    check('a change from a stale page gets 412 and the page loads again', lambda: (expect(other.get_by_text(re.compile('Someone changed this meanwhile'))).to_be_visible(), expect(other.get_by_role('article', name='Reply by Ravi').get_by_role('button', name='Show again')).to_be_visible()))
    other.close()
    reply().get_by_role('button', name='Show again').click(); said('Reply shown again.')
    reply().get_by_role('button', name='Remove').click(); said('Reply removed. This cannot be undone.')
    check('a removed reply cannot be shown again', lambda: (expect(reply().get_by_text('Removed', exact=True)).to_be_visible(), expect(reply().get_by_role('button', name='Show again')).to_have_count(0)))
    check('the history says what happened to the reply', lambda: (expect(pg.get_by_role('listitem').filter(has_text='set a reply to hidden').first).to_be_visible(), expect(pg.get_by_role('listitem').filter(has_text='set a reply to removed')).to_be_visible()))

    # 6b. The same for a thread: a decision from a stale page is refused.
    pg.goto(B + '/threads/' + rpt); expect(pg.get_by_role('button', name='Unassign')).to_be_visible()
    other = c.new_page(); signin('meera', other); other.goto(B + '/threads/' + rpt); expect(other.get_by_role('button', name='Unassign')).to_be_visible()
    pg.get_by_label('Change the status').select_option('in_progress'); pg.get_by_role('button', name='Change status').click(); said('Status changed to In progress.')
    other.get_by_role('button', name='Unassign').click()
    check('a thread change from a stale page gets 412, and the page shows the new status', lambda: (expect(other.get_by_text(re.compile('Someone changed this meanwhile'))).to_be_visible(), expect(other.locator('section[aria-label="Status"]')).to_contain_text('In progress'), expect(other.get_by_role('button', name='Unassign')).to_be_visible()))
    other.get_by_role('button', name='Unassign').click()
    check('after the reload the same change goes through', lambda: expect(other.get_by_text('Unassigned.').first).to_be_visible())
    other.close()

    # 7. An internal note with picked readers.
    signin('priya'); pg.goto(B + '/notes'); pg.get_by_role('button', name='New note').click()
    pg.get_by_role('button', name='Save note').click()
    check('a note needs readers, a title and text', lambda: (expect(pg.get_by_text('Error: Pick at least one reader.')).to_be_visible(), expect(pg.get_by_text('Error: Give the note a title.')).to_be_visible()))
    pg.get_by_label('Run (code)').fill('b71-001')
    pg.get_by_role('button', name='Show people of this Run').click()
    # Ravi's reply was removed above, so the author no longer sees him; Asha wrote the thread.
    check('the Run\'s people the author may see are offered', lambda: (expect(pg.get_by_label('People of this Run').locator('option', has_text='Asha')).to_have_count(1), expect(pg.get_by_label('People of this Run').locator('option', has_text='Ravi')).to_have_count(0)))
    pg.get_by_label('Add by email').fill('nisha@example.ac.in'); pg.get_by_role('button', name='Add the person with this email').click()
    check('an author may not look people up by email, and is told so', lambda: expect(pg.get_by_text(re.compile('You may not look people up by email'))).to_be_visible())
    pg.get_by_label('Add by user id').fill('not-an-id'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('a wrong user id is refused', lambda: expect(pg.get_by_text(re.compile('A user id looks like'))).to_be_visible())
    pg.get_by_label('Add by user id').fill(NISHA); pg.get_by_role('button', name='Add the person with this user id').click()
    expect(pg.get_by_role('list', name='Readers').get_by_role('listitem')).to_have_count(1)
    pg.get_by_label('Add by user id').fill(NISHA); pg.get_by_role('button', name='Add the person with this user id').click()
    check('a reader is added once', lambda: (expect(pg.get_by_text(re.compile('is already a reader'))).to_be_visible(), expect(pg.get_by_role('list', name='Readers').get_by_role('listitem')).to_have_count(1)))
    pg.get_by_label('About').select_option('user'); pg.get_by_label('Their user id').fill('a0000000-0000-4000-8000-0000000000a1')
    check('the person a note is about is not offered as a reader', lambda: expect(pg.get_by_label('People of this Run').locator('option', has_text='Asha')).to_have_count(0))
    pg.get_by_label('Title').fill('Watch the tone in week 2'); pg.get_by_label('Note', exact=True).fill('Asha asked about loops; a reply to her was removed.')
    pg.get_by_role('button', name='Save note').click()
    pg.wait_for_url(re.compile(r'/threads/NOT-')); expect(pg.get_by_role('heading', name='Watch the tone in week 2')).to_be_visible(); note = pg.url.rsplit('/', 1)[1]
    check('a note about a person says who, not "this Run"', lambda: expect(pg.get_by_text('About this Run')).to_have_count(0))
    check('the note is saved with its readers', lambda: (expect(pg.get_by_text('Who reads this')).to_be_visible(), expect(pg.locator('dd', has_text='and staff who read notes')).to_be_visible()))
    check('the author may edit the note at first', lambda: expect(pg.get_by_role('button', name='Edit')).to_be_visible())
    check('a note has no internal-reply box', lambda: expect(pg.get_by_label('Internal reply (only staff see this)')).to_have_count(0))
    signin('nisha'); pg.goto(B + '/notes')
    check('the picked reader (a staff member of the Run) reads it', lambda: expect(pg.get_by_role('link', name='Watch the tone in week 2')).to_be_visible())
    pg.goto(B + '/threads/' + note); pg.get_by_label('Your reply').fill('Noted, thanks.'); pg.get_by_role('button', name='Post reply').click()
    check('the reader may reply', lambda: expect(pg.get_by_text('Noted, thanks.')).to_be_visible())
    signin('asha'); pg.goto(B + '/threads/' + note)
    check('the person the note is about cannot see it', lambda: expect(pg.get_by_text('Not found. The thread does not exist, or you may not see it.')).to_be_visible())

    # 8. Phones: nothing wider than the screen on the new pages.
    m = b.new_context(viewport={'width': 360, 'height': 800}); mp = m.new_page(); mp.on('pageerror', lambda e: errs.append(str(e)))
    signin('gopal', mp)
    for path in ['/threads/' + grv, '/me']:
        mp.goto(B + path); mp.wait_for_timeout(800)
        w = mp.evaluate('document.documentElement.scrollWidth')
        check(f'360 px: {path} fits ({w})', lambda: (w <= 360) or (_ for _ in ()).throw(AssertionError(w)))
    signin('meera', mp)
    for path in ['/infractions', '/threads/' + rpt]:
        mp.goto(B + path); mp.wait_for_timeout(800)
        w = mp.evaluate('document.documentElement.scrollWidth')
        check(f'360 px: {path} fits ({w})', lambda: (w <= 360) or (_ for _ in ()).throw(AssertionError(w)))
    signin('priya', mp); mp.goto(B + '/notes'); mp.get_by_role('button', name='New note').click(); mp.get_by_label('Run (code)').fill('b71-001'); mp.wait_for_timeout(300)
    w = mp.evaluate('document.documentElement.scrollWidth')
    check(f'360 px: the note form fits ({w})', lambda: (w <= 360) or (_ for _ in ()).throw(AssertionError(w)))
    check('no page errors', lambda: (not errs) or (_ for _ in ()).throw(AssertionError(errs[:3])))
print(passed, 'passed,', len(failed), 'failed', failed)
