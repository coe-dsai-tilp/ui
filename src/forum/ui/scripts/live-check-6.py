# Review of PR #8 (30 Dec): a stale page, a lost connection, a slow tab, long threads.
# Live mode, on a fresh database with the people of README.md, the forum service
# with file storage (S3) and `npm run dev:api`. Python Playwright. Exits 1 on a failure.
#   1. Two Grievance Officers: a file still being checked makes the page read the
#      thread again. The second officer's "Assign to me" must get 412, not take over.
#   2. A reply whose post fails keeps the text and the page; one whose answer is lost
#      after it was saved is not saved twice when sent again.
#      A reply refused on a locked thread is posted once it is open again.
#   3. Switching queue tabs quickly never shows one tab's threads under another.
#   4. A thread with more than 500 replies shows them all, and a new one.
import hashlib, json, os, re, subprocess, sys, time, urllib.request, urllib.error, uuid
from playwright.sync_api import sync_playwright, expect

B = os.getenv('FORUM_UI', 'http://localhost:5174')
F = os.getenv('FORUM_API', 'http://localhost:8092/forum/api/v1')
PSQL = ['psql', '-q', '-h', '/tmp', '-U', 'postgres']
ok, bad = 0, []

def check(name, fn):
    global ok
    try:
        fn(); ok += 1; print('ok  ', name)
    except Exception as e:
        bad.append(name); print('FAIL', name, str(e).splitlines()[0][:200])

def api(m, p, who, body=None, match=None):
    h = {'Authorization': f'Bearer dev:{who}', 'Accept': 'application/json'}
    if body is not None: h['Content-Type'] = 'application/json'
    if m == 'POST': h['Idempotency-Key'] = str(uuid.uuid4())
    if match: h['If-Match'] = match
    r = urllib.request.Request(F + p, method=m, headers=h, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(r) as x:
        return json.loads(x.read() or b'null'), x.headers.get('ETag')

def sql(db, q):
    return subprocess.run(PSQL + ['-d', db, '-At', '-c', q], check=True, capture_output=True, text=True).stdout.strip()

# Meera is a second Grievance Officer, Gopal also a forum moderator (two queue tabs).
for user, role in [('a0000000-0000-4000-8000-0000000000a3', 'grievance_officer'), ('a0000000-0000-4000-8000-0000000000a4', 'forum_moderator')]:
    sql('commons_dev', f"""INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by)
     SELECT gen_random_uuid(), '{user}', id, 'platform', NULL, NULL FROM role WHERE name='{role}'""")

# Asha's complaint, with a file that stays "being checked" (no scanner here).
g, _ = api('POST', '/threads', 'asha', {'type': 'grievance', 'title': 'Marks not shown', 'body': 'My quiz marks are missing.'})
data = b'%PDF-1.4 marks'
up, _ = api('POST', f"/threads/{g['id']}/attachments", 'asha', {'name': 'marks.pdf', 'content_type': 'application/pdf', 'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
urllib.request.urlopen(urllib.request.Request(up['upload']['url'], method=up['upload'].get('method') or 'PUT', headers=up['upload'].get('headers') or {}, data=data))
print('   ', g['ref'], up['attachment'].get('scan_status'))

SLOW = """(() => { const f = window.fetch; window.fetch = async (...a) => {
  const u = String(a[0] && a[0].url || a[0]); const m = ((a[1] && a[1].method) || 'GET').toUpperCase();
  const rule = (window.__slow || []).find(r => r.m === m && new RegExp(r.u).test(u));
  if (!rule) return f(...a);
  const res = await f(...a);
  // lose: the service got it, but the answer never comes back (once).
  if (rule.lose) { window.__slow = window.__slow.filter(r => r !== rule); throw new TypeError('Failed to fetch'); }
  await new Promise(r => setTimeout(r, rule.d)); return res; }; })()"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    errs = []
    def page(who):
        c = b.new_context(viewport={'width': 1280, 'height': 900}); c.add_init_script(SLOW)
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(B + '/signin'); pg.get_by_label('Or another name').fill(who); pg.get_by_role('button', name='Sign in', exact=True).click()
        expect(pg.get_by_text(re.compile('Signed in as'))).to_be_visible()
        return pg

    # 1. Two officers on one complaint.
    gopal, meera = page('gopal'), page('meera')
    for pg in (gopal, meera):
        pg.goto(B + '/threads/' + g['ref']); expect(pg.get_by_text('Nobody yet')).to_be_visible()
    gopal.get_by_role('button', name='Assign to me').click(); expect(gopal.get_by_text('Assigned to you.')).to_be_visible()
    meera.wait_for_timeout(5000)  # the file check reads again meanwhile
    check("meera's page still shows the old thread", lambda: expect(meera.get_by_text('Nobody yet')).to_be_visible())
    meera.get_by_role('button', name='Assign to me').click()
    check('her Assign to me gets 412 and the page loads again', lambda: (expect(meera.get_by_text(re.compile('Someone changed this meanwhile'))).to_be_visible(), expect(meera.locator('dd', has_text='Grievance Officer')).to_be_visible()))
    check("gopal still handles it", lambda: api('GET', f"/threads/{g['ref']}", 'gopal')[0]['assignee_id'] == 'a0000000-0000-4000-8000-0000000000a4' or (_ for _ in ()).throw(AssertionError('assignee changed')))

    # 2. A reply when the connection fails.
    d, _ = api('POST', '/threads', 'asha', {'type': 'discussion', 'run': 'b71-001', 'title': 'Loops', 'body': 'For or while?'})
    asha = page('asha'); asha.goto(B + '/threads/' + d['ref']); expect(asha.get_by_role('heading', name='Loops')).to_be_visible()
    # The connection drops: nothing reaches the service, the reload after it neither.
    asha.context.set_offline(True)
    asha.get_by_label('Your reply').fill('Use for with range.'); asha.get_by_role('button', name='Post reply').click()
    check('a failed post keeps the thread on screen', lambda: (expect(asha.get_by_text(re.compile('Check the connection|Could not reach'))).to_be_visible(), expect(asha.get_by_role('heading', name='Loops')).to_be_visible()))
    check('and the typed text', lambda: expect(asha.get_by_label('Your reply')).to_have_value('Use for with range.'))
    check('the page is not called Not found', lambda: expect(asha.get_by_role('heading', name='Not found')).to_have_count(0))
    asha.context.set_offline(False)
    asha.get_by_role('button', name='Post reply').click()
    check('sent again, it is posted once', lambda: (expect(asha.get_by_text('Reply posted.')).to_be_visible(), expect(asha.get_by_text('Use for with range.')).to_have_count(1)))
    # The answer is lost after the service saved the reply.
    asha.evaluate("window.__slow = [{m: 'POST', u: '/replies$', lose: true}]")
    asha.get_by_label('Your reply').fill('Or while for a condition.'); asha.get_by_role('button', name='Post reply').click()
    expect(asha.get_by_text(re.compile('Check the connection|Could not reach'))).to_be_visible()
    saved = lambda: sum(1 for x in api('GET', f"/threads/{d['id']}/replies?limit=100", 'asha')[0]['items'] if x['body'] == 'Or while for a condition.')
    check('(the service did save it, though the answer was lost)', lambda: saved() == 1 or (_ for _ in ()).throw(AssertionError(saved())))
    asha.get_by_role('button', name='Post reply').click()
    expect(asha.get_by_text('Reply posted.')).to_be_visible()
    check('sent again, it is not saved twice', lambda: saved() == 1 or (_ for _ in ()).throw(AssertionError(f'saved {saved()} times')))
    check('the box is empty after it is posted', lambda: expect(asha.get_by_label('Your reply')).to_have_value(''))
    # A refusal is final for its key: refused on a locked thread, the same text is
    # posted once the thread is open again.
    def status(to):
        _, etag = api('GET', f"/threads/{d['id']}", 'meera')
        api('POST', f"/threads/{d['id']}/status", 'meera', {'status': to}, match=etag)
    status('locked')
    asha.get_by_label('Your reply').fill('While loops check first.'); asha.get_by_role('button', name='Post reply').click()
    expect(asha.get_by_text('This thread is closed for replies.')).to_be_visible()
    status('open')
    # Back to the thread inside the app (no reload), then the same text again.
    asha.get_by_role('navigation', name='Main').get_by_role('link').first.click(); asha.wait_for_timeout(800)
    asha.go_back(); expect(asha.get_by_label('Your reply')).to_be_visible()
    asha.get_by_label('Your reply').fill('While loops check first.'); asha.get_by_role('button', name='Post reply').click()
    check('refused on a locked thread, the same text posts once it is open', lambda: (expect(asha.get_by_text('Reply posted.')).to_be_visible(), expect(asha.get_by_text('While loops check first.')).to_have_count(1)))

    # 3. Queue tabs: a slow post report list must not land under Grievances.
    api('POST', '/threads', 'ravi', {'type': 'post_report', 'run': 'b71-001', 'reason': 'other', 'title': 'Report: other', 'body': 'Off topic.', 'target': {'kind': 'thread', 'id': d['id']}})
    gopal.goto(B + '/'); gopal.evaluate("window.__slow = [{m: 'GET', u: 'type=post_report', d: 3000}]")
    gopal.get_by_role('link', name=re.compile('queue', re.I)).first.click()
    expect(gopal.get_by_role('tab', name='Reports on posts')).to_be_visible(); gopal.get_by_role('tab', name='Grievances').click()
    gopal.wait_for_timeout(4000)
    check('after a quick switch, Grievances shows grievances only', lambda: (expect(gopal.get_by_text('Marks not shown')).to_be_visible(), expect(gopal.get_by_text('Report: other')).to_have_count(0)))
    gopal.evaluate('window.__slow = []')

    # 4. A long thread: 520 replies, then one more.
    long, _ = api('POST', '/threads', 'asha', {'type': 'discussion', 'run': 'b71-001', 'title': 'Long thread', 'body': 'Many replies.'})
    sql('forum_dev', f"""INSERT INTO reply (thread_id, author_id, internal, body, created_at)
      SELECT '{long['id']}', 'a0000000-0000-4000-8000-0000000000a2', false, 'Old reply ' || i, now() - interval '1 day' + i * interval '1 second' FROM generate_series(1, 520) i""")
    asha.goto(B + '/threads/' + long['ref'])
    check('all 520 replies show', lambda: (expect(asha.get_by_role('heading', name='520 replies')).to_be_visible(timeout=20000), expect(asha.get_by_text('Old reply 520', exact=True)).to_be_visible()))
    asha.get_by_label('Your reply').fill('Reply number 521.'); asha.get_by_role('button', name='Post reply').click()
    check('a new reply after them is seen', lambda: (expect(asha.get_by_text('Reply posted.')).to_be_visible(timeout=20000), expect(asha.get_by_text('Reply number 521.')).to_be_visible(), expect(asha.get_by_role('heading', name='521 replies')).to_be_visible()))

    check('no page errors', lambda: errs == [] or (_ for _ in ()).throw(AssertionError(errs)))
    b.close()

print(f'\n{ok} passed, {len(bad)} failed', bad)
sys.exit(1 if bad else 0)
