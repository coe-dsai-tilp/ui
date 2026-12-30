# Live checks of files and invited people (npm run dev:api). The forum service
# must have file storage (FORUM_S3_* pointing at MinIO or another S3 that allows
# PUT and GET from this page's origin). There is no virus scanner yet, so the
# test marks files clean or blocked in the database, as the scanner would:
#   FORUM_DB_URL (default postgres://postgres@localhost:5432/forum_dev?host=/tmp)
# Run on a fresh database (people from scripts/forum-people.sql, Asha and Ravi enrolled in b71-001).
import re, os, subprocess, time
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174')
DB = os.getenv('FORUM_DB_URL', 'postgres://postgres@localhost:5432/forum_dev?host=/tmp')
passed = 0; failed = []; errs = []
def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print('ok  ', name)
    except Exception as e:
        failed.append(name); print('FAIL', name, str(e).splitlines()[0][:200])
def scan(name, status):
    out = subprocess.run(['psql', DB, '-tAc', f"update attachment set scan_status = '{status}' where name = '{name}' and scan_status = 'pending' returning id"], capture_output=True, text=True)
    assert out.stdout.strip(), out.stderr
PNG = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415478da63f8ffff3f0005fe02fea7d6a4c50000000049454e44ae426082')
f = lambda name, mime, data: {'name': name, 'mimeType': mime, 'buffer': data}
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); ctx = b.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    said = lambda t: expect(pg.get_by_text(t).first).to_be_visible()
    pick = lambda label='Attach a file (optional)': pg.get_by_label(label, exact=True)
    def signin(who):
        pg.goto(B + '/signin'); pg.get_by_label('Or another name').fill(who); pg.get_by_role('button', name='Sign in', exact=True).click()
        expect(pg.get_by_text(re.compile('Signed in as'))).to_be_visible()

    # A complaint with a file.
    signin('asha'); pg.goto(B + '/grievances/new')
    pg.get_by_label('Title').fill('Marks missing'); pg.get_by_label('What happened').fill('Quiz 2 marks are not on my record.')
    pick().set_input_files(f('marks.pdf', 'application/pdf', b'%PDF-1.4 marks'))
    pg.get_by_role('button', name='Send complaint').click(); pg.wait_for_url(re.compile('/threads/GRV-')); grv = pg.url.rsplit('/', 1)[1]
    files = pg.get_by_role('list', name='Files on the opening post')
    check('complaint sent; its file is being checked', lambda: (expect(files.get_by_text('marks.pdf')).to_be_visible(), expect(files.get_by_text(re.compile('Being checked'))).to_be_visible()))
    scan('marks.pdf', 'clean')
    check('once clean, the page shows Download by itself', lambda: expect(pg.get_by_role('button', name='Download marks.pdf')).to_be_visible(timeout=10000))
    def dl():
        with pg.expect_download() as d: pg.get_by_role('button', name='Download marks.pdf').click()
        path = d.value.path(); assert open(path, 'rb').read() == b'%PDF-1.4 marks', 'bytes differ'
        assert d.value.suggested_filename == 'marks.pdf', d.value.suggested_filename
    check('Download gives back the same bytes and name', dl)

    # Add a second file to the opening post; the scanner blocks it.
    pg.get_by_role('button', name='Add a file').click(); pick('Add a file').set_input_files(f('photo.png', 'image/png', PNG)); pg.get_by_role('button', name='Add the file').click()
    check('second file added', lambda: said(re.compile('photo.png added')))
    scan('photo.png', 'blocked')
    check('a blocked file says so, with no Download', lambda: (expect(pg.get_by_text(re.compile('Blocked: it did not pass'))).to_be_visible(timeout=10000), expect(pg.get_by_role('button', name='Download photo.png')).to_have_count(0)))
    pick('Attach a file (optional)').set_input_files(f('setup.exe', 'application/x-msdownload', b'MZ'))
    check('a program is refused before sending', lambda: said(re.compile('A EXE file cannot be attached')))

    # The officer sees the file, replies with one, invites Ravi.
    signin('gopal'); pg.goto(B + '/threads/' + grv)
    check('officer sees the clean file', lambda: expect(pg.get_by_role('button', name='Download marks.pdf')).to_be_visible())
    pg.get_by_label('Your reply').fill('Please see the attached rule.'); pick().set_input_files(f('rule.txt', 'text/plain', b'Rule 4.2'))
    pg.get_by_role('button', name='Post reply').click(); said('Reply posted.')
    check('officer reply has its file', lambda: expect(pg.get_by_role('article', name='Reply by Grievance Officer').get_by_text('rule.txt')).to_be_visible())
    pg.get_by_role('button', name='Invite people').click()
    pg.get_by_label('Add by user id', exact=True).fill('a0000000-0000-4000-8000-0000000000a1'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('the author cannot be invited', lambda: said(re.compile('filed it, so already takes part')))
    pg.get_by_label('Add by user id', exact=True).fill('not-an-id'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('a bad user id is refused', lambda: said(re.compile('A user id looks like')))
    pg.get_by_label('Add by user id', exact=True).fill('A0000000-0000-4000-8000-0000000000A2'); pg.get_by_role('button', name='Add the person with this user id').click()
    # Core does not give the officer names (user.read), so a new person shows in short.
    check('Ravi picked by id (any case)', lambda: expect(pg.get_by_role('button', name=re.compile('^Remove (Ravi|User 0000a2)$'))).to_be_visible())
    pg.get_by_role('button', name='Save who is invited').click()
    check('saved through the service; history names Ravi', lambda: (said(re.compile('The invited person can now see')), expect(pg.get_by_role('list', name='Invited people').get_by_text('Ravi')).to_be_visible(), said(re.compile('invited Ravi'))))  # named from the history

    signin('ravi'); pg.goto(B + '/threads/' + grv)
    check('Ravi, invited, sees the complaint and the clean file', lambda: (expect(pg.get_by_role('heading', name='Marks missing')).to_be_visible(), expect(pg.get_by_role('button', name='Download marks.pdf')).to_be_visible()))
    check('Ravi cannot add a file to the opening post', lambda: expect(pg.get_by_role('button', name='Add a file')).to_have_count(0))
    pg.get_by_label('Your reply').fill('Mine are missing too.'); pick().set_input_files(f('ravi.txt', 'text/plain', b'mine'))
    pg.get_by_role('button', name='Post reply').click()
    check('Ravi replies with a file', lambda: (said('Reply posted.'), expect(pg.get_by_role('article', name='Reply by Ravi').get_by_text('ravi.txt')).to_be_visible()))

    signin('gopal'); pg.goto(B + '/threads/' + grv)
    pg.get_by_role('button', name='Change who is invited').click(); pg.get_by_role('button', name='Remove Ravi').click(); pg.get_by_role('button', name='Save who is invited').click()
    check('officer removes Ravi', lambda: (said('Saved. Nobody else is invited now.'), said(re.compile('removed Ravi'))))
    signin('ravi'); pg.goto(B + '/threads/' + grv)
    check('Ravi no longer sees it', lambda: expect(pg.get_by_role('heading', name='Marks missing')).to_have_count(0))

    # A content report with a file; the Run author invites a co-author.
    signin('asha'); pg.goto(B + '/report-problem?run=b71-001&item=b71-001-02')
    pg.get_by_label('What is wrong').fill('Slides do not open'); pg.get_by_label('Details').fill('The PDF on lesson 2 fails.')
    pick().set_input_files(f('error.png', 'image/png', PNG)); pg.get_by_role('button', name='Send report').click()
    pg.wait_for_url(re.compile('/threads/CPR-')); cpr = pg.url.rsplit('/', 1)[1]
    check('report sent with its file', lambda: expect(pg.get_by_role('list', name='Files on the opening post').get_by_text('error.png')).to_be_visible())
    signin('priya'); pg.goto(B + '/threads/' + cpr)
    check('the Run author sees the file, still being checked', lambda: expect(pg.get_by_text(re.compile('Being checked'))).to_be_visible())
    pg.get_by_role('button', name='Invite people').click(); pg.get_by_role('button', name='Show people of this Run').click()
    sel = pg.get_by_label('People of this Run')
    check('Run people offered without the reporter', lambda: (expect(sel.locator('option', has_text='Asha')).to_have_count(0), expect(sel.locator('option')).not_to_have_count(1)))

    # A discussion: a reply with a file, and no invite.
    signin('ravi'); pg.goto(B + '/runs/b71-001/discussions'); pg.get_by_role('button', name='New discussion').click()
    pg.get_by_label('Title').fill('Error on install'); pg.get_by_label('Message').fill('pip fails, log attached.')
    pg.get_by_role('button', name='Post', exact=True).click(); pg.wait_for_url(re.compile('/threads/DIS-')); dis = pg.url.rsplit('/', 1)[1]
    pg.get_by_label('Your reply').fill('Log:'); pick().set_input_files(f('pip.txt', 'text/plain', b'error: x')); pg.get_by_role('button', name='Post reply').click()
    check('discussion reply with a file', lambda: (said('Reply posted.'), expect(pg.get_by_role('article', name='Reply by Ravi').get_by_text('pip.txt')).to_be_visible()))
    signin('asha'); pg.goto(B + '/threads/' + dis)
    check('another learner sees the reply file', lambda: expect(pg.get_by_role('article', name='Reply by Ravi').get_by_text('pip.txt')).to_be_visible())
    signin('meera'); pg.goto(B + '/threads/' + dis)
    check('a discussion has no Invited people', lambda: expect(pg.get_by_role('heading', name='Invited people')).to_have_count(0))

    pg.set_viewport_size({'width': 390, 'height': 800}); signin('asha'); pg.goto(B + '/threads/' + grv)
    check('390 px: no sideways scroll', lambda: (lambda w: (_ for _ in ()).throw(AssertionError(w)) if w > 391 else None)(pg.evaluate('document.documentElement.scrollWidth')))
    check('no page errors', lambda: (_ for _ in ()).throw(AssertionError(errs[:3])) if errs else None)
    b.close()
print(f'\n{passed} passed, {len(failed)} failed'); [print(' -', x) for x in failed]
