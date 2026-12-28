# Browser check of the forum UI in stub mode (npm run dev). Needs Python Playwright.
import re
from playwright.sync_api import sync_playwright, expect
import os
B=os.getenv('FORUM_UI', 'http://localhost:5174'); n=0; errs=[]
def ok(s):
    global n; n+=1; print('ok  ',s)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox']); pg=b.new_page(viewport={'width':390,'height':844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    def go(path, who): pg.goto(B+path+('&' if '?' in path else '?')+'as='+who); pg.wait_for_timeout(300)
    go('/','visitor'); expect(pg.get_by_text('Sign in to use the forum.')).to_be_visible(); ok('visitor asked to sign in')
    go('/runs/b71-001/discussions','asha'); pg.get_by_role('button',name='New discussion').click(); pg.get_by_role('button',name='Post',exact=True).click()
    expect(pg.get_by_text('Error: Write a title.')).to_be_visible(); ok('empty discussion refused')
    pg.get_by_label('Title').fill('Stub question'); pg.get_by_label('Message').fill('Body'); pg.get_by_role('button',name='Post',exact=True).click()
    expect(pg.get_by_role('heading',name='Stub question')).to_be_visible(); ok('discussion posted')
    pg.get_by_label('Your reply').fill('A reply'); pg.get_by_role('button',name='Post reply').click(); expect(pg.get_by_text('Reply posted.')).to_be_visible(); ok('reply posted')
    go('/runs/b71-001/discussions','kiran'); expect(pg.get_by_text('No discussions to show.')).to_be_visible(); expect(pg.get_by_role('button',name='New discussion')).to_have_count(0); ok('learner of another Run sees nothing and cannot post')
    go('/threads/DIS-2026-000002','asha'); expect(pg.get_by_text('Only a fool would ask this.')).to_have_count(0); ok('hidden reply not shown to others')
    go('/threads/DIS-2026-000002','kiran'); expect(pg.get_by_text('Not found. The thread does not exist, or you may not see it.')).to_be_visible(); ok('non-member: not found')
    go('/threads/DIS-2026-000002','meera'); expect(pg.get_by_text('Only a fool would ask this.')).to_be_visible(); expect(pg.get_by_role('button',name='Show again')).to_be_visible(); ok('moderator sees hidden reply with Show again')
    check_no=pg.get_by_role('button',name='Assign to me')
    expect(check_no).to_have_count(0); ok('discussions have no assignee (pgdb rule)')
    go('/queue','meera'); expect(pg.get_by_role('tab')).to_have_count(1); ok('moderator: one queue tab')
    go('/queue','gopal'); expect(pg.get_by_role('link',name='Wrong name on my certificate')).to_be_visible(); expect(pg.get_by_role('button',name='Overdue (1)')).to_be_visible(); ok('officer queue with overdue count')
    go('/threads/GRV-2026-000001','asha'); expect(pg.get_by_text('Legal name in Core matches.', exact=False)).to_have_count(0); expect(pg.get_by_role('button',name='Withdraw')).to_be_visible(); ok('author: no internal reply, can withdraw')
    go('/threads/GRV-2026-000001','ravi'); expect(pg.get_by_text('Not found.', exact=False)).to_be_visible(); ok('another learner cannot see a grievance')
    go('/threads/GRV-2026-000002','gopal'); pg.get_by_label('Change the status').select_option('dismissed'); pg.get_by_label('Resolution').fill('Refund was already made.'); pg.get_by_role('button',name='Change status').click()
    expect(pg.get_by_text('Status changed to Dismissed.')).to_be_visible(); ok('officer dismisses with resolution')
    go('/threads/CPR-2026-000001','priya'); expect(pg.get_by_role('heading',name='Handle this content problem report')).to_be_visible(); ok('author handles content report')
    go('/notes','admin'); expect(pg.get_by_role('link',name='Run sent back: add captions')).to_be_visible(); ok('admin reads notes')
    go('/notes','priya'); expect(pg.get_by_role('link',name='Run sent back: add captions')).to_be_visible(); ok('author reads the note addressed to them')
    go('/notes','asha'); expect(pg.get_by_text('No notes you may read.')).to_be_visible(); ok('learner reads no notes')
    go('/grievances/new','ravi'); pg.get_by_label('Title').fill('T'); pg.get_by_label('What happened').fill('B'); pg.get_by_role('button',name='Send complaint').click()
    expect(pg.get_by_text('Only you and the Grievance Officer see this complaint.')).to_be_visible(); ok('grievance filed')
print(n,'passed; errors',errs)
