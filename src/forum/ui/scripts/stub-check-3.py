# Stub-mode checks of files and invited people (npm run dev). Python Playwright.
import re, os
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174'); passed = 0; failed = []; errs = []
def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print('ok  ', name)
    except Exception as e:
        failed.append(name); print('FAIL', name, str(e).splitlines()[0][:200])
PNG = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415478da63f8ffff3f0005fe02fea7d6a4c50000000049454e44ae426082')
f = lambda name, mime, data: {'name': name, 'mimeType': mime, 'buffer': data}
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); pg = b.new_page(viewport={'width': 1280, 'height': 900}, accept_downloads=True); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '/?as=asha'); expect(pg.get_by_text(re.compile('Prototype persona'))).to_be_visible()
    def be(who): pg.get_by_label(re.compile('Prototype persona')).select_option(who); pg.wait_for_timeout(250)
    def go(path): pg.evaluate("p => { const a = document.createElement('a'); a.href = p; document.body.appendChild(a); a.click(); a.remove(); }", path); pg.wait_for_timeout(500)
    said = lambda t: expect(pg.get_by_text(t).first).to_be_visible()
    pick = lambda label='Attach a file (optional)': pg.get_by_label(label, exact=True)

    # A seeded, checked file can be downloaded.
    be('asha'); go('/threads/GRV-2026-000001')
    check('seeded clean file has Download', lambda: expect(pg.get_by_role('button', name='Download certificate.png')).to_be_visible())
    def dl():
        with pg.expect_download() as d: pg.get_by_role('button', name='Download certificate.png').click()
        assert d.value.suggested_filename == 'certificate.png', d.value.suggested_filename
    check('Download gives the file with its name', dl)
    be('gopal'); go('/threads/GRV-2026-000001')
    check('the handler sees the file too', lambda: expect(pg.get_by_role('button', name='Download certificate.png')).to_be_visible())
    be('ravi'); go('/threads/GRV-2026-000001')
    check('someone else cannot see the complaint or its file', lambda: expect(pg.get_by_role('button', name='Download certificate.png')).to_have_count(0))

    # Checks before sending.
    be('asha'); go('/threads/DIS-2026-000001')
    pick().set_input_files(f('tool.zip', 'application/zip', b'PK\x03\x04' + b'0' * 20))
    check('a zip is refused with a reason', lambda: said(re.compile('A ZIP file cannot be attached')))
    pick().set_input_files(f('big.pdf', 'application/pdf', b'%PDF' + b'0' * (10 * 1024 * 1024 + 1)))
    check('a file over 10 MB is refused', lambda: said(re.compile(r'The limit is 10\.0 MB')))
    pick().set_input_files(f('empty.txt', 'text/plain', b''))
    check('an empty file is refused', lambda: said('Error: The file is empty.'))
    pick().set_input_files(f('shot.png', 'image/png', PNG))
    check('a good file clears the error and shows its size', lambda: (expect(pg.get_by_text(re.compile('Error: '))).to_have_count(0), expect(pg.get_by_role('button', name='Remove the file')).to_be_visible()))
    pg.get_by_role('button', name='Remove the file').click()
    check('Remove the file empties the box', lambda: (expect(pg.get_by_role('button', name='Remove the file')).to_have_count(0), expect(pick()).to_have_value('')))

    # A reply with a file: pending, then clean.
    pick().set_input_files(f('shot.png', 'image/png', PNG))
    pg.get_by_label('Your reply').fill('Here is a screenshot.'); pg.get_by_role('button', name='Post reply').click(); said('Reply posted.')
    mine = pg.get_by_role('article', name='Reply by Asha').last
    check('the new file is being checked', lambda: expect(mine.get_by_text(re.compile('Being checked for viruses'))).to_be_visible())
    check('after the check it can be downloaded', lambda: expect(mine.get_by_role('button', name='Download shot.png')).to_be_visible(timeout=8000))
    check('the reply box is empty again', lambda: (expect(pg.get_by_label('Your reply')).to_have_value(''), expect(pick()).to_have_value(''), expect(pg.get_by_role('button', name='Remove the file')).to_have_count(0)))
    pick().set_input_files(f('virus-test.txt', 'text/plain', b'x'))
    pg.get_by_label('Your reply').fill('And the log.'); pg.get_by_role('button', name='Post reply').click(); said('Reply posted.')
    check('a file that fails the check says Blocked, with no Download', lambda: (expect(pg.get_by_text(re.compile('Blocked: it did not pass'))).to_be_visible(timeout=8000), expect(pg.get_by_role('button', name='Download virus-test.txt')).to_have_count(0)))
    be('ravi'); go('/threads/DIS-2026-000001')
    check('others in the Run see the reply file', lambda: expect(pg.get_by_role('button', name='Download shot.png')).to_be_visible())
    check('only the author may add a file to the opening post', lambda: expect(pg.get_by_role('button', name='Add a file')).to_have_count(0))
    go('/threads/DIS-2026-000003')
    check('a locked thread offers no file', lambda: expect(pick()).to_have_count(0))

    # Add a file to one's own opening post.
    be('asha'); go('/threads/CPR-2026-000001')
    pg.get_by_role('button', name='Add a file').click()
    check('Add the file waits for a file', lambda: expect(pg.get_by_role('button', name='Add the file')).to_be_disabled())
    pick('Add a file').set_input_files(f('notes.txt', 'text/plain', b'hello'))
    pg.get_by_role('button', name='Add the file').click()
    check('the opening post gets the file', lambda: (said(re.compile('notes.txt added')), expect(pg.get_by_role('list', name='Files on the opening post').get_by_text('notes.txt')).to_be_visible()))

    # The forms: a report and a complaint with a file.
    go('/report-problem?run=b71-001&item=b71-001-03')
    pg.get_by_label('What is wrong').fill('The diagram is cut off'); pg.get_by_label('Details').fill('The right side of the figure is missing.')
    pick().set_input_files(f('shot.png', 'image/png', PNG)); pg.get_by_role('button', name=re.compile('Send')).click()
    pg.wait_for_url(re.compile('/threads/CPR-')); pg.wait_for_timeout(400)
    check('report sent with its file', lambda: expect(pg.get_by_role('list', name='Files on the opening post').get_by_text('shot.png')).to_be_visible())
    go('/grievances/new')
    pg.get_by_label(re.compile('Title|What is it about|In a few words')).first.fill('Fee receipt missing')
    pg.get_by_label('What happened').fill('I paid but got no receipt.')
    pick().set_input_files(f('receipt.pdf', 'application/pdf', b'%PDF-1.4 test'))
    pg.get_by_role('button', name=re.compile('Send')).click()
    pg.wait_for_url(re.compile('/threads/GRV-')); pg.wait_for_timeout(400)
    check('complaint sent with its file', lambda: expect(pg.get_by_role('list', name='Files on the opening post').get_by_text('receipt.pdf')).to_be_visible())

    # Invited people: Gopal invites Asha to Ravi's complaint.
    be('meera'); go('/threads/DIS-2026-000001')
    check('a discussion has no invite', lambda: expect(pg.get_by_role('heading', name='Invited people')).to_have_count(0))
    be('asha'); go('/threads/GRV-2026-000002')
    check('before: Asha cannot see Ravi\'s complaint', lambda: expect(pg.get_by_text('I was charged twice')).to_have_count(0))
    be('gopal'); go('/threads/GRV-2026-000002')
    check('handler: nobody invited yet', lambda: expect(pg.get_by_text(re.compile('Nobody is invited'))).to_be_visible())
    pg.get_by_role('button', name='Invite people').click()
    pg.get_by_label('Add by user id', exact=True).fill('u-ravi'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('the author cannot be invited', lambda: said(re.compile('Ravi filed it')))
    pg.get_by_label('Add by user id', exact=True).fill('u-gopal'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('the handler cannot invite themselves', lambda: said('You already handle it.'))
    pg.get_by_label('Add by user id', exact=True).fill('u-asha'); pg.get_by_role('button', name='Add the person with this user id').click()
    check('Asha picked (1 of 10)', lambda: (expect(pg.get_by_role('button', name='Remove Asha')).to_be_visible(), said('Who is invited (1 of 10)')))
    pg.get_by_role('button', name='Cancel').last.click()
    check('Cancel keeps nobody invited', lambda: expect(pg.get_by_text(re.compile('Nobody is invited'))).to_be_visible())
    pg.get_by_role('button', name='Invite people').click()
    pg.get_by_label('Add by user id', exact=True).fill('u-asha'); pg.get_by_role('button', name='Add the person with this user id').click()
    pg.get_by_role('button', name='Save who is invited').click()
    check('saved, Asha listed, history says so', lambda: (said(re.compile('The invited person can now see')), expect(pg.get_by_role('list', name='Invited people').get_by_text('Asha')).to_be_visible(), said(re.compile('invited Asha'))))
    be('asha'); go('/threads/GRV-2026-000002')
    check('Asha now sees it and can reply', lambda: (expect(pg.get_by_text('I was charged twice').first).to_be_visible(), expect(pg.get_by_label('Your reply')).to_be_visible()))
    check('an invited person cannot add a file to the opening post', lambda: expect(pg.get_by_role('button', name='Add a file')).to_have_count(0))
    pg.get_by_label('Your reply').fill('I saw the double charge too.'); pg.get_by_role('button', name='Post reply').click()
    check('Asha replies', lambda: said('Reply posted.'))
    be('gopal'); go('/threads/GRV-2026-000002')
    pg.get_by_role('button', name='Change who is invited').click(); pg.get_by_role('button', name='Remove Asha').click()
    pg.get_by_role('button', name='Save who is invited').click()
    check('removed: nobody invited now', lambda: (said('Saved. Nobody else is invited now.'), said(re.compile('removed Asha'))))
    be('asha'); go('/threads/GRV-2026-000002')
    check('Asha cannot see it any more', lambda: expect(pg.get_by_label('Your reply')).to_have_count(0))

    # A content report, invite from the Run's people.
    be('priya'); go('/threads/CPR-2026-000001')
    pg.get_by_role('button', name='Invite people').click()
    pg.get_by_role('button', name='Show people of this Run').click()
    sel = pg.get_by_label('People of this Run')
    check('the Run\'s people are offered, not the author (Asha)', lambda: (expect(sel.locator('option', has_text='Ravi')).to_have_count(1), expect(sel.locator('option', has_text='Asha')).to_have_count(0)))
    sel.select_option(label='Ravi'); pg.get_by_role('button', name='Add the person chosen').click(); pg.get_by_role('button', name='Save who is invited').click()
    check('content report: Ravi invited', lambda: expect(pg.get_by_role('list', name='Invited people').get_by_text('Ravi')).to_be_visible())

    pg.set_viewport_size({'width': 390, 'height': 800}); go('/threads/GRV-2026-000001')
    check('390 px: no sideways scroll', lambda: (lambda w: (_ for _ in ()).throw(AssertionError(w)) if w > 391 else None)(pg.evaluate('document.documentElement.scrollWidth')))
    check('no page errors', lambda: (_ for _ in ()).throw(AssertionError(errs[:3])) if errs else None)
    b.close()
print(f'\n{passed} passed, {len(failed)} failed'); [print(' -', x) for x in failed]
