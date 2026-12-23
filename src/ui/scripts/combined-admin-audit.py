"""Browser regression for U4, U5, U10, U12, U14, U16, U18, U19, U22 and U41, and for
K1 to K5 and two page fixes from the claims audit, against a running UI preview.
Requires Python Playwright. Set UI_BASE. CHROMIUM may name a browser; otherwise chromium on
the path is used, or Playwright's own Chromium.
The fixture clock is the prototype's fixed clock. All actions use dummy personas.
"""
import json, os, traceback, shutil
from playwright.sync_api import sync_playwright

BASE=os.environ.get('UI_BASE','http://127.0.0.1:4399')
results=[]; errors=[]
def check(id, label, ok, actual=''):
    results.append({'finding':id,'test':label,'result':'PASS' if ok else 'FAIL','actual':str(actual)})
    print(id, label, results[-1]['result'], str(actual)[:180], flush=True)
def main(): return page.locator('main').inner_text()
def title(): return page.title()
def status(): return page.get_by_role('status').inner_text()
def button(name): return page.get_by_role('button',name=name,exact=True)
def click(name): button(name).click()
def select(label,value): page.locator("label").filter(has=page.get_by_text(label,exact=True)).locator("select").select_option(value)
def field(label,value): page.get_by_label(label,exact=True).fill(value)
def open_(route,persona):
    page.goto(BASE+route+'?as='+persona); page.get_by_label('Prototype persona').wait_for()
    page.locator('main h1').wait_for()
def nav(route):
    # Exercise the SvelteKit client-side navigation path without resetting in-memory state.
    page.evaluate("""path => { const a = document.createElement('a'); a.href=path; a.id='audit-nav'; a.textContent='Audit navigation'; document.body.append(a); }""",route)
    page.locator('#audit-nav').click()
    page.wait_for_url(BASE+route)
    page.locator('main h1').wait_for()
    page.evaluate("document.querySelector('#audit-nav')?.remove()")
def role(p): page.locator('header select').select_option(p)
def row(name): return page.get_by_role('row').filter(has_text=name)
def audit_rows(action):
    role('log_auditor'); nav('/admin/audit'); field('Filter by action or actor',action)
    # Wait for the filtered table to redraw before reading it, so an earlier filter's rows are not read.
    page.wait_for_function("a => [...document.querySelectorAll('tbody tr')].every(r => r.textContent.includes(a))",arg=action,timeout=3000)
    return page.locator('tbody tr').all_inner_texts()
def case(label,fn):
    try: fn()
    except Exception as exc:
        check(label,'interaction completed',False,str(exc).split('Call log:')[0])
        print(traceback.format_exc(),flush=True)
def invalid(label):
    x=page.get_by_label(label,exact=True)
    desc=x.get_attribute('aria-describedby')
    return x.get_attribute('aria-invalid')=='true' and bool(desc) and page.locator('[id="'+desc+'"]').count()==1
def identity():
    open_('/admin/users','org_admin')
    check('U5','org admin cannot correct identity',button('Correct').count()==0)
    role('platform_admin'); click('Correct')
    check('U5/U22','correction errors linked to fields',invalid('New legal name') and invalid('Reason for the correction'))
    field('New legal name','Asha Revised'); click('Correct')
    check('U5','missing reason keeps the typed name',page.get_by_label('New legal name',exact=True).input_value()=='Asha Revised' and invalid('Reason for the correction'))
    field('New legal name','Asha Revised'); field('Reason for the correction','Verified test correction'); click('Correct')
    check('U5','identity changed and errors cleared','Asha Revised' in main() and not invalid('New legal name'))
    check('U5','audit has old/new and reason',any('Asha Revised' in r and 'Asha Verma' in r and 'Verified test correction' in r for r in audit_rows('user.identity_correct')))
    role('learner'); nav('/me/notices')
    check('U5','account notice delivered','Asha Revised' in main())
def privacy():
    open_('/me/privacy','learner')
    click('Withdraw marketing')
    check('U10','withdrawal copy truthful','Prototype: no mail is sent either way' in main())
    nav('/me'); nav('/me/privacy')
    check('U14','withdrawal persists',row('marketing').filter(has_text='withdraw').count()==1)
    click('Allow marketing'); check('U14','grant appended',row('marketing').filter(has_text='grant').count()>=2)
    check('U14','withdraw audited',any('marketing' in r for r in audit_rows('consent.withdraw')))
    role('learner'); nav('/me/privacy')
    check('U10','erase initially disabled',button('Delete my account').is_disabled())
    page.get_by_label('I want my account and personal data erased').check()
    check('U10','one confirmation insufficient',button('Delete my account').is_disabled())
    page.get_by_label('I understand this is irreversible and I cannot cancel it').check(); click('Delete my account')
    check('U10','erasure text distinguishes simulation','recorded here only' in main() and 'Erasure is pending' in main())
def onboarding():
    open_('/onboarding','newuser')
    page.get_by_label('I consent to processing for using the platform (required)').check()
    page.get_by_label('Send me news about other courses (optional)').check(); click('Continue'); click('Continue')
    check('U14/U22','missing birth date tied to input',invalid('Date of birth'))
    field('Date of birth','2001-04-12'); click('Continue')
    field('Or type your own (1 to 64 characters, at least one letter)','New Learner'); click('Continue'); click('Confirm')
    nav('/me/privacy')
    check('U14','onboarding both consents recorded',row('platform_use').filter(has_text='grant').count()==1 and row('marketing').filter(has_text='grant').count()==1,main())
    check('U14','consents audited',sum('consent.grant' in r and 'newuser' in r for r in audit_rows('consent.grant'))>=2)
def incidents_forum():
    for persona,allowed in [('platform_admin',True),('privacy_officer',True),('log_auditor',False),('learner',False),('visitor',False)]:
        open_('/admin/incidents',persona); check('U12',persona+' incident permission',('Runbook' in main())==allowed)
    open_('/','forum_moderator')
    check('U16','queue link','https://forum.example/queue' in page.content() and 'forum.example/moderation' not in page.content())
    open_('/staff/runs/run-t5','moderator'); field('Reason (needed to send back, take down or restore)','Test reviewer note'); click('Send back to draft')
    role('author'); nav('/me/notices')
    check('U16','review thread link',page.locator('a[href*="/threads/"]').count()>0,page.content()[-300:])
def dates():
    open_('/staff/runs/run-t2','author')
    field('Capacity (empty for no limit)','abc'); field('starts at','2027-01-05T09:00:00'); click('Save')
    check('U18/U22','bad capacity and missing offset tied to fields',invalid('Capacity (empty for no limit)') and invalid('starts at'))
    field('Capacity (empty for no limit)','9'*400); field('starts at','2027-01-05T09:00:00+05:30'); click('Save')
    check('U18','overflow capacity refused',invalid('Capacity (empty for no limit)'),main()[:180])
    field('Capacity (empty for no limit)','12'); field('ends at','2027-01-04T09:00:00+05:30'); click('Save')
    check('U18','invalid run order refused',invalid('ends at'))
    field('ends at','2027-02-10T09:00:00+05:30'); click('Save')
    check('U18','valid save clears errors','200 saved' in main() and not invalid('ends at'))
    field('starts at','2027-02-30T09:00:00+05:30'); click('Save')
    check('K3','a day that does not exist is refused',invalid('starts at') and '200 saved' not in main(),main()[:180])
    field('starts at','2027-01-05T25:00:00+05:30'); click('Save')
    check('K3','an hour out of range is refused',invalid('starts at'))
    field('starts at','2028-02-29T09:00:00+05:30'); field('ends at','2028-03-31T18:00:00+05:30'); click('Save')
    check('K3','29 February in a leap year is accepted','200 saved' in main() and not invalid('starts at'),main()[:180])
    field('starts at','2028-02-29T09:00:00+14:59'); click('Save')
    check('K3','an offset beyond +14:00 is refused',invalid('starts at'))
    field('starts at','2028-02-29T09:00:00-14:30'); click('Save')
    check('K3','an offset beyond -14:00 is refused',invalid('starts at'))
    field('starts at','2028-02-29T09:00:00+14:00'); click('Save')
    check('K3','an offset of +14:00 is accepted','200 saved' in main() and not invalid('starts at'),main()[:180])
    nav('/staff/runs/run-t2/revisions'); field('Revision note (what changed and why)','Bad schedule')
    field('Start of Telling the story','2027-02-02T09:00'); field('End of Telling the story','2027-02-01T09:00'); click('Save schedule')
    check('U18/U22','invalid schedule tied to end field',invalid('End of Telling the story'))
def grants():
    open_('/staff/roles','org_admin')
    select('Role','learner')
    check('U19','only run scopes offered',all(x.startswith('run ') for x in page.locator('label').filter(has=page.get_by_text('Scope',exact=True)).locator('option').all_inner_texts()))
    field("User's exact email",'MINOR@students.example.ac.in'); click('Find'); select('Scope','run a3f-0b5'); click('Grant')
    check('U19/U2','admin grant cannot enrol in a draft','409 enrolment-closed' in main())
    select('Scope','run a3f-0b3')
    for email,code in [('newuser','403 onboarding-required'),('suspended','403 user-suspended')]:
        field("User's exact email",email+'@students.example.ac.in'); click('Find'); click('Grant')
        check('K1','admin grant refused for '+email,code in main() and row('run a3f-0b3').filter(has_text='learner').count()==0)
    field("User's exact email",'minor@students.example.ac.in'); click('Find'); click('Grant')
    check('U19','admin learner grant created','201 granted' in main())
    click('Grant'); check('U19','duplicate refused','409 already-enrolled' in main())
    role('minor'); nav('/runs/run-t2/items/a3f-0b3-02')
    check('U19/U3','admin enrolment enables progress',button('Mark done').count()==1); click('Mark done')
    nav('/me'); link=row('T2: Jan 2027 batch').get_by_role('link',name='T2: Jan 2027 batch').get_attribute('href')
    role('org_admin'); nav('/staff/roles')
    r=row('run a3f-0b3').filter(has_text='Merry Meena')
    r.get_by_role('button',name='End').click(); check('U19/U22','end requires reason',invalid('Reason for ending a grant'))
    field('Reason for ending a grant','Test removal'); r.get_by_role('button',name='End').click()
    check('U19','grant ended',r.get_by_role('button',name='End').count()==0)
    role('minor'); nav('/me')
    check('U19/U40','removed learner keeps same progress','1 of 4 done' in row('T2: Jan 2027 batch').inner_text())
    role('org_admin'); nav('/staff/roles'); select('Role','learner'); select('Scope','run a3f-0b3'); field("User's exact email",'minor@students.example.ac.in'); click('Find'); click('Grant')
    role('minor'); nav('/me'); check('U19/U40','admin reactivation retains same enrolment',row('T2: Jan 2027 batch').get_by_role('link',name='T2: Jan 2027 batch').get_attribute('href')==link)
def search_audit():
    open_('/staff/roles','moderator')
    field("User's exact email",'learner@students.example.ac.in'); click('Find')
    check('K5','search by email works for a role.grant holder','Found' in main(),main()[:160])
    check('K5','email search is audited as user.read',any('POST /users/search' in r for r in audit_rows('user.read')))
def paused_notice():
    # A completed learner still holds the learner grant, so a takedown must notify them (scenario 12 step 6).
    open_('/me/enrolments/enr-1','learner')
    click('Mark complete'); check('K4','enrolment completed first','Status completed' in main(),main()[:160])
    nav('/me/notices'); before=page.locator('main p',has_text='"T3: self-paced" was paused').count()
    role('org_admin'); nav('/staff/runs/run-t3')
    field('Reason (needed to send back, take down or restore)','Claims audit K4 takedown'); click('Take down')
    role('learner'); nav('/me/notices'); after=page.locator('main p',has_text='"T3: self-paced" was paused').count()
    check('K4','completed learner gets one new paused notice',after==before+1,f'before {before}, after {after}')
def signed_out():
    for route in ['/me','/me/privacy']:
        open_(route,'visitor')
        check('Page fix',route+' 401 refusal has a heading',page.locator('main h1').inner_text().strip()=='401 unauthenticated')
def completed_removal():
    open_('/staff/roles','org_admin')
    # The seeded T1 enrolment is completed; ending its learner grant must still remove it.
    r=row('run a3f-0b2').filter(has_text='Amazing Asha')
    field('Reason for ending a grant','Test completed removal'); r.get_by_role('button',name='End').click()
    role('learner'); nav('/me')
    check('U19','completed learner is removed when grant ends','T1: 2025 batch' in page.get_by_role('table',name='Withdrawn enrolments').inner_text() if page.get_by_role('table',name='Withdrawn enrolments').count() else False,main())
def revisions():
    open_('/staff/runs/run-t4/revisions','author')
    check('K2','draft with no revision offers no schedule save',button('Save schedule').count()==0 and 'No revisions yet' in main())
    click('Upload and build'); check('U22/U41','revision note required',invalid('Revision note (what changed and why)'))
    field('Revision note (what changed and why)','First draft revision'); click('Upload and build')
    check('U41','draft starts at revision 1',row('First draft revision').inner_text().strip().startswith('1'))
    field('Revision note (what changed and why)','Second draft revision'); click('Upload and build')
    check('U41','next revision 2',row('Second draft revision').inner_text().strip().startswith('2'))
    check('K2','schedule save offered once a revision exists',button('Save schedule').count()==1)
    nav('/staff/runs/run-t2/revisions')
    check('U41','another run isolated','First draft revision' not in main())
    nav('/staff/runs/run-t4/revisions'); check('U41','history retained','First draft revision' in main() and 'Second draft revision' in main())
    page.get_by_label('Prototype: this build fails').check(); field('Revision note (what changed and why)','Failed attempt'); click('Upload and build')
    check('U41','failed job no new revision','Rolled back' in main() and row('Failed attempt').count()==0)
def hidden_staff():
    for route in ['/staff/runs/run-t4','/staff/runs/run-t4/revisions']:
        open_(route,'learner'); check('U4',route+' hides title and details','404 not found' in main() and 'T4: draft' not in main()+title())
def previews():
    open_('/runs/run-t2','author'); check('U22','author sees hidden item','Old exercise' in main())
    role('learner'); check('U22','learner does not see hidden item','Old exercise' not in main())
    open_('/runs/run-t3/items/a3f-0b4-01','learner')
    check('U22','video name matches visible text',button('Play or pause').count()==1)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--single-process','--no-zygote'])
    page=b.new_page(); page.set_default_timeout(5000); page.on('pageerror',lambda e: errors.append(str(e)))
    for name,fn in [('U5',identity),('U10/U14',privacy),('U14',onboarding),('U12/U16',incidents_forum),('U18',dates),('U19',grants),('U19',completed_removal),('U41',revisions),('U22',previews),('U4',hidden_staff),('K5',search_audit),('K4',paused_notice),('401',signed_out)]:
        case(name,fn)
    b.close()
print(json.dumps({'checks':results,'page_errors':errors},indent=2))
print(f"{sum(r['result']=='PASS' for r in results)}/{len(results)} PASS; {len(errors)} page errors")
raise SystemExit(any(r['result']!='PASS' for r in results) or bool(errors))
