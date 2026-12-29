# Live check with the forum service run WITHOUT file storage (no FORUM_S3_*):
# the complaint or reply is kept and the page says the file was not attached.
import re, os
from playwright.sync_api import sync_playwright, expect
B = os.getenv('FORUM_UI', 'http://localhost:5174')
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox']); pg=b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto(B + '/signin'); pg.get_by_label('Or another name').fill('asha'); pg.get_by_role('button',name='Sign in',exact=True).click(); expect(pg.get_by_text(re.compile('Signed in as'))).to_be_visible()
    pg.goto(B + '/grievances/new'); pg.get_by_label('Title').fill('No storage'); pg.get_by_label('What happened').fill('x')
    pg.get_by_label('Attach a file (optional)',exact=True).set_input_files({'name':'a.txt','mimeType':'text/plain','buffer':b'a'}); pg.get_by_role('button',name='Send complaint').click()
    pg.wait_for_url(re.compile('/threads/GRV-'))
    expect(pg.get_by_text(re.compile('Your complaint was sent, but the file was not attached: Files cannot be attached right now'))).to_be_visible(); print('ok   complaint kept, clear message when storage is off')
    expect(pg.get_by_role('heading',name='No storage')).to_be_visible()
    pg.get_by_label('Your reply').fill('hi'); pg.get_by_label('Attach a file (optional)',exact=True).set_input_files({'name':'b.txt','mimeType':'text/plain','buffer':b'b'}); pg.get_by_role('button',name='Post reply').click()
    expect(pg.get_by_text(re.compile('Your reply was posted, but the file was not attached'))).to_be_visible(); expect(pg.get_by_text('hi',exact=True)).to_be_visible(); print('ok   reply kept, clear message')
    pg.goto(B + '/me'); pg.go_back(); pg.wait_for_timeout(800)
    assert pg.get_by_text(re.compile('but the file was not attached')).count()==0; print('ok   message not shown again later')
    assert not errs, errs; print('ok   no page errors'); b.close()
