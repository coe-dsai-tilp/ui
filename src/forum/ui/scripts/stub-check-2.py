# Stub-mode checks of the parts added on 29 Dec (npm run dev). Python Playwright.
import re, os
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174'); passed = 0; failed = []; errs = []
def check(name, fn):
    global passed
    try:
        fn(); passed += 1; print('ok  ', name)
    except Exception as e:
        failed.append(name); print('FAIL', name, str(e).splitlines()[0][:200])
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)))
    # The stub keeps its data in the page: switch persona with the picker, not by reloading.
    pg.goto(B + '/?as=asha'); expect(pg.get_by_text(re.compile('Prototype persona'))).to_be_visible()
    def be(who): pg.get_by_label(re.compile('Prototype persona')).select_option(who); pg.wait_for_timeout(250)
    # A client-side link click, so SvelteKit navigates without a reload.
    def go(path): pg.evaluate("p => { const a = document.createElement('a'); a.href = p; document.body.appendChild(a); a.click(); a.remove(); }", path); pg.wait_for_timeout(500)
    said = lambda t: expect(pg.get_by_text(t).first).to_be_visible()

    # Infractions: the seeded one against Kiran.
    be('meera'); go('/infractions')
    check('moderator: Infractions page lists the seeded warning', lambda: (expect(pg.get_by_text('INF-2026-000001')).to_be_visible(), expect(pg.get_by_role('heading', name='Kiran')).to_be_visible()))
    be('asha'); go('/infractions')
    check('learner: no Infractions link, a message instead', lambda: (expect(pg.get_by_role('navigation', name='Main').get_by_role('link', name='Infractions')).to_have_count(0), expect(pg.get_by_text(re.compile('Only forum moderators'))).to_be_visible()))
    be('kiran'); go('/me')
    check('kiran sees the warning with Appeal', lambda: (expect(pg.get_by_text('INF-2026-000001')).to_be_visible(), expect(pg.get_by_role('link', name='Appeal this warning')).to_be_visible()))
    pg.get_by_role('link', name='Appeal this warning').click(); pg.wait_for_timeout(400)
    pg.get_by_label('What happened').fill('I was joking with a friend.'); pg.get_by_role('button', name='Send appeal').click(); pg.wait_for_timeout(500)
    check('appeal filed as a grievance naming the infraction', lambda: (expect(pg.get_by_text('Appeal against an infraction')).to_be_visible(), expect(pg.get_by_text('INF-2026-000001').first).to_be_visible()))
    grv = pg.url.rsplit('/', 1)[1].split('?')[0]
    be('meera'); go('/threads/' + grv)
    check('who recorded it cannot see the appeal', lambda: expect(pg.get_by_text(re.compile('^Not found. The thread does not exist'))).to_be_visible())
    be('gopal'); go('/threads/' + grv)
    pg.get_by_role('button', name='Overturn the infraction').click(); pg.get_by_role('button', name='Yes, overturn it').click()
    check('officer overturns it', lambda: said('Infraction INF-2026-000001 overturned.'))
    be('kiran'); go('/me')
    check('kiran: overturned, no Appeal link', lambda: (expect(pg.get_by_text('Overturned').first).to_be_visible(), expect(pg.get_by_role('link', name='Appeal this warning')).to_have_count(0)))

    # Record one from a report: asha reports ravi's reply, meera records.
    be('asha'); go('/threads/DIS-2026-000001')
    pg.get_by_role('article', name='Reply by Ravi').get_by_role('button', name='Report this post').click()
    pg.get_by_label('Reason').select_option('abuse'); pg.get_by_role('button', name='Send report').click(); said(re.compile('Report sent'))
    be('meera'); go('/queue'); pg.get_by_role('link', name='Report: abuse or disrespect').click(); pg.wait_for_timeout(400)
    check('moderator sees the reported reply and its writer', lambda: expect(pg.get_by_text(re.compile('Reported reply, written by Ravi'))).to_be_visible())
    pg.get_by_role('button', name='Record an infraction').click(); pg.get_by_label('What it is for').fill('Be kind.'); pg.get_by_role('button', name='Record infraction').click()
    check('infraction recorded against Ravi', lambda: said(re.compile(r'Infraction INF-2026-000002 recorded\. Ravi gets a Notice')))

    # Reply ETag in the stub: hide, then a stale page cannot remove.
    go('/threads/DIS-2026-000001')
    check('moderator: per-reply Hide (can.moderate)', lambda: expect(pg.get_by_role('article', name='Reply by Ravi').get_by_role('button', name='Hide')).to_be_visible())

    # Edit one's own new reply, not an old one.
    be('ravi'); go('/threads/DIS-2026-000001')
    check('an old reply (past 5 minutes) has no Edit', lambda: expect(pg.get_by_role('article', name='Reply by Ravi').first.get_by_role('button', name='Edit')).to_have_count(0))
    pg.get_by_label('Your reply').fill('Also, tuples can be keys of a dict.'); pg.get_by_role('button', name='Post reply').click(); said('Reply posted.')
    last = pg.get_by_role('article', name='Reply by Ravi').last
    last.get_by_role('button', name='Edit').click(); pg.get_by_label('Edit your reply').fill('Also, tuples can be dict keys.'); pg.get_by_role('button', name='Save reply').click()
    check('a new reply can be edited', lambda: (said('Reply saved.'), expect(pg.get_by_text('Also, tuples can be dict keys.')).to_be_visible()))

    # A note with readers, a warning for a reader without a staff role.
    be('vikram'); go('/notes'); pg.get_by_role('button', name='New note').click()
    pg.get_by_label('Run (code)').fill('b71-001'); pg.get_by_role('button', name='Show people of this Run').click()
    pg.get_by_label('People of this Run').select_option(label='Patient Priya'); pg.get_by_role('button', name='Add the person chosen').click()
    pg.get_by_label('People of this Run').select_option(label='Asha'); pg.get_by_role('button', name='Add the person chosen').click()
    check('two readers picked from the Run', lambda: expect(pg.get_by_role('list', name='Readers').get_by_role('listitem')).to_have_count(2))
    pg.get_by_role('button', name='Remove Asha').click()
    check('a reader can be removed', lambda: expect(pg.get_by_role('list', name='Readers').get_by_role('listitem')).to_have_count(1))
    pg.get_by_label('People of this Run').select_option(label='Asha'); pg.get_by_role('button', name='Add the person chosen').click()
    pg.get_by_label('Add by email').fill('ravi@example.ac.in'); pg.get_by_role('button', name='Add the person with this email').click()
    check('vikram may not search by email', lambda: expect(pg.get_by_text(re.compile('You may not look people up by email'))).to_be_visible())
    pg.get_by_label('Title').fill('Captions'); pg.get_by_label('Note', exact=True).fill('Lesson 2 needs captions.'); pg.get_by_role('button', name='Save note').click(); pg.wait_for_timeout(500)
    check('saved, with a warning naming the reader who cannot read it', lambda: (expect(pg.get_by_text(re.compile(r'Note NOT-2026-\d+ saved'))).to_be_visible(), expect(pg.get_by_role('listitem').filter(has_text='Asha holds no staff permission')).to_be_visible()))
    be('priya'); go('/notes')
    check('priya (a picked reader, author of the Run) reads it', lambda: expect(pg.get_by_role('link', name='Captions', exact=True)).to_be_visible())
    be('asha'); go('/notes')
    check('asha (picked, but a learner) does not', lambda: expect(pg.get_by_role('link', name='Captions', exact=True)).to_have_count(0))
    be('admin'); go('/notes'); pg.get_by_role('button', name='New note').click()
    pg.get_by_label('Add by email').fill('dev@example.ac.in'); pg.get_by_role('button', name='Add the person with this email').click()
    check('admin (user.read) adds a reader by email', lambda: expect(pg.get_by_role('list', name='Readers')).to_contain_text('Dev (author)'))
    pg.get_by_label('About').select_option('user'); pg.get_by_label('Their user id').fill('u-dev')
    pg.get_by_label('Title').fill('About Dev'); pg.get_by_label('Note', exact=True).fill('x'); pg.get_by_role('button', name='Save note').click(); pg.wait_for_timeout(400)
    check('the person a note is about cannot be its reader (service rule)', lambda: expect(pg.get_by_text('The person a note is about cannot be picked as a reader.')).to_be_visible())
    # An error goes away once the field is changed, and comes back on submit if still wrong.
    be('asha'); go('/runs/b71-001/discussions'); pg.get_by_role('button', name='New discussion').click(); pg.get_by_role('button', name='Post', exact=True).click()
    check('empty discussion: both errors shown', lambda: (expect(pg.get_by_text('Error: Write a title.')).to_be_visible(), expect(pg.get_by_text('Error: Write what you want to discuss.')).to_be_visible()))
    pg.get_by_label('Title').fill('Loops')
    check('typing a title clears only its error', lambda: (expect(pg.get_by_text('Error: Write a title.')).to_have_count(0), expect(pg.get_by_text('Error: Write what you want to discuss.')).to_be_visible()))
    pg.get_by_label('Title').fill(''); pg.get_by_role('button', name='Post', exact=True).click()
    check('submit again checks again', lambda: expect(pg.get_by_text('Error: Write a title.')).to_be_visible())
    check('no page errors', lambda: (not errs) or (_ for _ in ()).throw(AssertionError(errs[:3])))
print(passed, 'passed,', len(failed), 'failed', failed)
