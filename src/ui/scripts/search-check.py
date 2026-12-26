"""Browser check of the lesson search page (/search), NOT a live DB test.

The Core API is simulated in the browser. The search service is either the
sample results of VITE_SEARCH_MOCK=1, or a small stand-in server started by this
script, which answers in the format of the search repo (docs/api.md) and records
what the page sends. It checks the page, not the real search service.

Sample results:
    npm run dev:api                      # .env.api has VITE_SEARCH_MOCK=1
    python3 scripts/search-check.py
Stand-in service, through the dev server's proxy:
    SEARCH_TARGET=http://localhost:8099 VITE_SEARCH_MOCK=0 npm run dev:api
    python3 scripts/search-check.py

Needs Python Playwright. UI_BASE, API_BASE and STANDIN_PORT change the addresses.
"""
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv('UI_BASE', 'http://localhost:5173')
API = os.getenv('API_BASE', 'http://localhost:8080').rstrip('/')
PORT = int(os.getenv('STANDIN_PORT', '8099'))
CHROME = os.getenv('CHROMIUM') or shutil.which('chromium') or None
passed = 0

def ok(label):
    global passed
    passed += 1
    print('ok  ', label)

# The simulated Core API: who is signed in, by token.
users = {
    'dev:learner': ({'id': 'u-learner', 'display_name': 'Lena Learner', 'email': 'l@example.test', 'status': 'active', 'onboarding': {'finished': True}, 'grants': []}, []),
    'dev:staff': ({'id': 'u-staff', 'display_name': 'Sam Staff', 'email': 's@example.test', 'status': 'active', 'onboarding': {'finished': True}, 'grants': []},
                  [{'permission': 'run.write', 'scope': {'type': 'platform', 'id': None}}]),
}
def core(route):
    req = route.request
    path = req.url.split('/api/v1', 1)[1].split('?', 1)[0]
    headers = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,OPTIONS'}
    if req.method == 'OPTIONS':
        route.fulfill(status=204, headers=headers); return
    token = (req.headers.get('authorization') or '').removeprefix('Bearer ')
    user, held = users.get(token, (None, []))
    if path == '/users/me' and user: obj = user
    elif path == '/users/me/permissions': obj = {'items': held}
    elif path in ('/courses', '/users/me/enrolments'): obj = {'items': [], 'next_cursor': None}
    else:
        route.fulfill(status=404, headers=headers, content_type='application/json', body='{"title":"Not found"}'); return
    route.fulfill(status=200, headers=headers, content_type='application/json', body=json.dumps(obj))

# The stand-in search service. NEXT is the answer to the next search.
seen = []
NEXT = {'status': 200, 'body': {'items': [], 'next_cursor': None}, 'headers': {}}
def lesson(n, title, kind, anchor, snippet, allowed=True):
    return {'course': {'id': 'c1', 'short': 'intro-signals', 'code': 'a3f', 'title': 'Introduction to Signals'},
            'run': {'id': 'r1', 'short': 'a3f-0b2', 'name': 'January 2027'},
            'item_id': f'a3f-0b2-{n}', 'title': title, 'kind': kind,
            'read': {'allowed': allowed, 'via': 'gated', 'href': f'/api/v1/runs/a3f-0b2/items/a3f-0b2-{n}', 'expires_at': None},
            'matches': [{'anchor': anchor, 'snippet': snippet}]}
FOUR = [
    lesson('01', 'Notes', 'pdf', {'page_start': 12, 'page_end': 13}, 'pages snippet'),
    lesson('02', 'Deck', 'slides', {'slide': 4}, 'slide snippet'),
    lesson('03', 'Marks', 'sheet', {'sheet': 'Grades', 'range': 'A1:F40'}, 'sheet snippet'),
    lesson('04', 'Lecture', 'video', {'t_start': 870, 't_end': 960}, '<b>not bold</b> video snippet'),
    lesson('05', 'Whole', 'pdf', None, 'whole snippet', allowed=False),
]
class Standin(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        seen.append({'path': self.path, 'ctype': self.headers.get('Content-Type'), 'auth': self.headers.get('Authorization'), 'body': body.decode()})
        self.send_response(NEXT['status'])
        self.send_header('Content-Type', 'application/json' if NEXT['status'] == 200 else 'application/problem+json')
        for k, v in NEXT['headers'].items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(json.dumps(NEXT['body']).encode())
    def log_message(self, *a): pass

def problem(status, type_, title, extra=None, headers=None):
    body = {'type': f'https://commons.example/problems/{type_}', 'title': title, 'status': status}
    body.update(extra or {})
    return {'status': status, 'body': body, 'headers': headers or {}}

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'] if CHROME else [])
    pg = b.new_page()
    pg.route(f'{API}/api/v1/**', core)

    def as_user(token):
        pg.goto(BASE + '/')
        pg.evaluate('t => t ? sessionStorage.setItem("api-token", t) : sessionStorage.removeItem("api-token")', token)
        pg.goto(BASE + '/search')
        expect(pg.get_by_role('heading', name='Search lessons')).to_be_visible()

    def ask(q):
        box = pg.get_by_label('Question')
        box.fill(q)
        pg.get_by_role('button', name='Search').click()
        expect(pg.get_by_text('Searching...')).to_have_count(0)

    as_user(None)
    expect(pg.get_by_role('link', name='Search lessons')).to_be_visible(); ok('header links to the search page')
    ask('   ')
    expect(pg.get_by_text('Error: Write what to search for.')).to_be_visible(); ok('an empty question is refused before sending')
    mock = pg.get_by_text('Sample results:').count() > 0

    if mock:
        print('Mode: sample results (VITE_SEARCH_MOCK=1)')
        ask('sampling')
        expect(pg.locator('section h2')).to_have_count(1); ok('visitor finds only the public sample lesson')
        expect(pg.get_by_text('Slide 4:')).to_be_visible(); ok('slide anchor shown')
        as_user('dev:learner')
        expect(pg.get_by_text('Lena Learner', exact=True).first).to_be_visible()
        ask('sampling')
        expect(pg.locator('section h2')).to_have_count(3); ok('learner also finds the enrolled sample lessons')
        expect(pg.get_by_text('14:30 to 16:00:')).to_be_visible(); ok('video anchor shown as time')
        as_user('dev:staff')
        ask('sampling')
        expect(pg.locator('section h2')).to_have_count(4); ok('staff also finds the hidden sample lesson')
        ask('zzzz nothing')
        expect(pg.get_by_text('No lessons found for "zzzz nothing".')).to_be_visible(); ok('empty answer shown')
    else:
        print(f'Mode: stand-in search service on port {PORT}')
        srv = ThreadingHTTPServer(('127.0.0.1', PORT), Standin)
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        NEXT = {'status': 200, 'body': {'items': FOUR, 'next_cursor': None}, 'headers': {}}
        ask('  why do signals overlap  ')
        r = seen[-1]
        assert r['path'] == '/api/v1/search', r; ok('dev proxy sends POST /api/v1/search to the service')
        assert json.loads(r['body']) == {'filter': {'q': 'why do signals overlap'}, 'limit': 10}, r['body']; ok('body is exactly {filter: {q}, limit} with q trimmed')
        assert r['ctype'] == 'application/json', r; ok('Content-Type is application/json')
        assert r['auth'] is None, r; ok('a visitor sends no token')
        for label in ['Pages 12 to 13:', 'Slide 4:', 'Sheet Grades, A1:F40:', '14:30 to 16:00:', 'Whole lesson:']:
            expect(pg.get_by_text(label)).to_be_visible()
        ok('all four anchor kinds and the whole lesson are shown')
        expect(pg.get_by_text('<b>not bold</b> video snippet')).to_be_visible(); ok('snippet is shown as text, not HTML')
        expect(pg.get_by_role('link', name='Open January 2027')).to_have_count(4); ok('open link only where read.allowed is true')

        as_user('dev:learner')
        NEXT = {'status': 200, 'body': {'items': [], 'next_cursor': None}, 'headers': {}}
        ask('nothing here')
        assert seen[-1]['auth'] == 'Bearer dev:learner', seen[-1]; ok('signed in user sends the same bearer token as to the API')
        expect(pg.get_by_text('No lessons found for "nothing here".')).to_be_visible(); ok('empty list is not an error')

        NEXT = {'status': 200, 'body': {'items': FOUR[:1], 'next_cursor': None}, 'headers': {}}
        ask('notes')
        NEXT = problem(503, 'core-unavailable', 'Core unavailable')
        ask('notes again')
        expect(pg.get_by_role('alert')).to_contain_text('Search is unavailable right now'); ok('core-unavailable message')
        expect(pg.locator('section h2')).to_have_count(0); ok('no results at all when Core is down, not even earlier ones')

        cases = [
            (problem(429, 'rate-limited', 'Too many', headers={'Retry-After': '30'}), 'Try again in 30 seconds'),
            (problem(422, 'validation', 'Invalid', {'errors': [{'pointer': '/filter/q', 'message': 'At most 500 characters.'}]}), 'At most 500 characters.'),
            (problem(403, 'user-suspended', 'Suspended'), 'Your account is suspended'),
            (problem(403, 'onboarding-required', 'Onboarding'), 'Finish onboarding'),
            (problem(401, 'unauthenticated', 'Unauthenticated'), 'Your sign-in is no longer valid'),
        ]
        for nxt, text in cases:
            NEXT = nxt
            ask('anything')
            expect(pg.get_by_role('alert')).to_contain_text(text)
            ok(f'{nxt["body"]["type"].rsplit("/", 1)[-1]} message')
        srv.shutdown()
    b.close()
print(f'{passed} passed')
