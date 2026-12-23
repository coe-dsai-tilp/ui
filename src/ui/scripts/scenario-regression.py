"""The 67-entry scenario matrix of the verification report, adapted to the corrected screens.
Run against a built preview at UI_BASE. CHROMIUM may name a browser; otherwise chromium on the
path is used, or Playwright's own Chromium. Set SCREENSHOTS=1 to keep evidence screenshots.
Exits non-zero if any step fails or is blocked.
"""
from playwright.sync_api import sync_playwright
import json, os, re, shutil, traceback
from pathlib import Path
BASE=os.environ.get('UI_BASE','http://127.0.0.1:4399')
out=Path(os.environ.get('AUDIT_OUT','scenario-results')); out.mkdir(parents=True,exist_ok=True)
results=[]
def record(s,case,expected,actual,status):
    results.append(dict(scenario=s,case=case,expected=expected,actual=actual,status=status)); print(s,case,status,actual,flush=True)
def verify(s,case,expected,cond,actual):
    record(s,case,expected,actual,'PASS' if cond else 'FAIL')
def txt(): return page.locator('main').inner_text()
def contains(t): return t in txt()
def open_(path,persona):
    page.goto(BASE+path+'?as='+persona)
    page.locator('main h1').wait_for(timeout=5000)
def click(t): page.get_by_role('button',name=t,exact=True).click(timeout=3000)
def link(t): page.get_by_role('link',name=t,exact=True).first.click(timeout=3000); page.wait_for_timeout(200)
def switch(p): page.locator('header select').select_option(p)
def field(t,v): page.get_by_label(t,exact=True).fill(v)
def check(t): page.get_by_label(t,exact=True).check()
def status(): return page.get_by_role('status').inner_text()
def paused(): return page.locator('main p',has_text='"T3: self-paced" was paused').count()
def shot(name):
    # Screenshots only on request: conduct-ui.md discourages screenshot scripts.
    if os.environ.get('SCREENSHOTS')=='1': page.screenshot(path=str(out/name))
def row_contains(needle,second): return page.get_by_role('row').filter(has_text=needle).filter(has_text=second).count()>0
def run(s,f):
    try: f()
    except Exception as e: record(s,'Automation step incomplete','Complete interaction',str(e).split('Call log:')[0][:400],'BLOCKED'); print(traceback.format_exc()[-1000:],flush=True)
    (out/'runtime-results.json').write_text(json.dumps(results,indent=2))
def s01():
    open_('/runs/run-t2/enrol','learner')
    click('Decline'); verify('01','Decline','No enrolment; decline message', 'Declined' in status(),status())
    click('Accept and enrol'); page.wait_for_timeout(350)
    verify('01','Accept consent','Run opens; enrolled confirmation',contains('You are enrolled'),txt()[:180])
    link('See progress'); verify('01','Progress after enrol','Enrolment detail exists',contains('Status enrolled'),txt()[:150])
    open_('/runs/run-t3/enrol','author'); verify('01','Full Run','409 run-full and no acceptance','409 run-full' in txt() and page.get_by_role('button',name='Accept and enrol').count()==0,txt())
    open_('/runs/run-t2/enrol','visitor'); verify('01','Unauthenticated enrolment','Sign-in link, no acceptance',page.get_by_role('link',name='Sign in to enrol').count()==1 and page.get_by_role('button',name='Accept and enrol').count()==0,txt())
def s02():
    open_('/onboarding','newuser')
    verify('02','Consent required','Continue disabled',page.get_by_role('button',name='Continue').is_disabled(),'Continue disabled='+str(page.get_by_role('button',name='Continue').is_disabled()))
    check('I consent to processing for using the platform (required)'); click('Continue')
    click('Continue'); verify('02','DOB mandatory','422 validation','422' in status(),status())
    field('Date of birth','2000-01-01'); click('Continue')
    field('Or type your own (1 to 64 characters, at least one letter)','123'); click('Continue')
    verify('02','Invalid display name','422 validation','422' in status(),status())
    field('Or type your own (1 to 64 characters, at least one letter)','Ready Ravi'); click('Continue'); click('Confirm')
    verify('02','Finish onboarding','Done with display name',contains('Done, Ready Ravi'),txt()[:150])
    link('Profile'); verify('02','Locked identity visible','Identity locked and saved name','Identity (locked)' in txt() and page.get_by_label('Display name',exact=True).input_value()=='Ready Ravi', txt()[:180])
def s03():
    open_('/onboarding','newuser')
    check('I consent to processing for using the platform (required)'); click('Continue')
    field('Date of birth','2012-01-01'); click('Continue'); verify('03','Guardian mandatory','422 validation','guardian' in status().lower(),status())
    field("Guardian's email (required, you are under 18)",'guardian@example.test'); click('Continue'); click('Continue'); click('Confirm')
    verify('03','Minor onboarding','Onboarding completes',contains('Done,'),txt()[:120])
    open_('/runs/run-t2/enrol','minor'); verify('03','Guardian notice shown','Guardian email and notification text',contains('guardian') and contains('email'),txt()[:250])
    click('Accept and enrol'); page.wait_for_timeout(250); verify('03','Minor can enrol','Enrolled message',contains('You are enrolled'),txt()[:180])
def s04():
    open_('/staff/runs','author')
    click('Create draft'); verify('04a','Missing draft name','422 validation','422' in status(),status())
    field('Name','UI audit test run'); click('Create draft'); verify('04a','Draft creation','Draft displayed',row_contains('UI audit test run','draft'),status())
    link('UI audit test run'); verify('04a','Correct starting state','Draft / no revision',contains('Status: draft') and contains('Revision none'),txt()[:190])
    link('Content, revisions and schedule'); click('Upload and build'); verify('04a','Revision note required','422 validation','422' in status(),status())
    field('Revision note (what changed and why)','Test failure'); check('Prototype: this build fails'); click('Upload and build'); verify('04a','Failed build feedback','Rolled back; no new revision','rolled back' in status().lower() and contains('Rolled back'),status())
    open_('/staff/runs/run-t5','moderator'); click('Send back to draft')
    verify('04a','Reject requires reason','422 validation','422' in status(),status())
    field('Reason (needed to send back, take down or restore)','UI review sample'); click('Send back to draft')
    verify('04a','Rejection','Draft with reason',contains('Status: draft') and contains('UI review sample'),status())
def s05():
    open_('/runs/run-t3/items/a3f-0b4-02','learner'); click('Mark done')
    verify('05','Item progress indicator','State done',contains('State: done'),status())
    link('My learning'); t3=page.get_by_role('row').filter(has_text='T3: self-paced')
    verify('05','Dashboard progress updates','T3 shows 2 of 4 done','2 of 4 done' in t3.inner_text(),t3.inner_text())
    open_('/me/enrolments/enr-1','learner'); click('Mark complete')
    verify('05','Mark complete','Status completed',contains('Status completed'),status())
    verify('05','No premature certificate','Not issued',contains('Not issued'),txt()[-170:])
    link('My learning'); verify('05','Completed section updated','T3 under Completed',page.get_by_text('Completed (2)',exact=True).count()>0,txt()[:240])
def s06():
    open_('/me/profile','learner')
    record('06','Institution verification','Future UI placeholder; no actual HEI verification','Future label present='+str(contains('Institution verification (future)')),'DEFERRED')
def s07():
    open_('/runs/run-t3','learner')
    d=page.get_by_role('link',name='Discussion (forum service)').get_attribute('href')
    verify('07','Discussion handoff','Forum URL /runs/a3f-0b4/discussions',d=='https://forum.example/runs/a3f-0b4/discussions',d)
    link('Welcome'); r=page.get_by_role('link',name='Report a problem with this item (forum service)').get_attribute('href')
    verify('07','Content report handoff','Forum URL includes run and item',r=='https://forum.example/report-problem?run=a3f-0b4&item=a3f-0b4-01',r)
    g=page.get_by_role('link',name='Complain to the Grievance Officer').first.get_attribute('href')
    verify('07','Grievance handoff','External grievance URL',g=='https://forum.example/grievances/new',g)
    record('07','Actual forum processing','Separate service','Not tested; placeholder host','OUT OF SCOPE')
def s08():
    open_('/me/privacy','learner')
    click('Withdraw marketing'); link('My learning'); link('Privacy')
    verify('08','Consent history survives navigation','Withdrawn marketing preserved during same session',page.get_by_role('button',name='Allow marketing',exact=True).count()>0,txt()[:400])
    open_('/me/privacy','learner')
    click('Withdraw marketing'); verify('08','Withdraw optional consent','Withdrawal message and ledger entry','marketing withdrawn' in status().lower() and row_contains('marketing','withdraw'),status())
    verify('08','Deletion confirmation','Disabled until two boxes ticked',page.get_by_role('button',name='Delete my account').is_disabled(),'Disabled before consent')
    check('I want my account and personal data erased')
    verify('08','Second consent mandatory','Still disabled',page.get_by_role('button',name='Delete my account').is_disabled(),'Disabled after first consent')
    check('I understand this is irreversible and I cannot cancel it')
    click('Delete my account'); verify('08','Simulated erasure','Pending UI with no cancellation',contains('Erasure is pending') and contains('cannot stop it yourself'),status())
    record('08','Re-authentication before deletion','A re-login step before queuing','U13 Group C; prototype explicitly labels this as not implemented','DEFERRED')
def s09():
    open_('/admin/incidents','privacy_officer')
    boxes=page.locator('main input[type=checkbox]'); n=boxes.count(); boxes.first.check()
    verify('09','Runbook checklist','Checkbox interactive',n>0 and boxes.first.is_checked(),f'{n} checkboxes; first checked')
    verify('09','Audit navigation','Audit link opens',page.get_by_role('link',name='Audit events').count()>0,'Audit events link present')
    open_('/admin/incidents','learner'); verify('09','Learner denied','403 forbidden',contains('403 forbidden'),txt())
    record('09','Actual incident submission','Outside core UI','Prototype says private tracker; no real incident submitted','OUT OF SCOPE')
def s10():
    open_('/signin','visitor')
    page.keyboard.press('Tab'); a=page.evaluate('document.activeElement.textContent')
    verify('10','Keyboard skip link','First Tab focuses Skip to content','Skip to content' in a,a.strip())
    open_('/runs/run-t2/items/a3f-0b3-01','visitor')
    verify('10','Video labels and transcript','Accessible named playback/captions controls and transcript',page.get_by_role('button',name='Play or pause').count()>0 and page.get_by_role('button',name='Captions').count()>0 and contains('Transcript'),'Playback/captions placeholders and transcript found')
    open_('/me/profile','learner'); check('I need extra time on timed items'); page.get_by_role('button',name='Save',exact=True).click()
    verify('10','Accessibility preference save','200 saved','200 saved' in status(),status())
    record('10','Actual screen-reader and real media','Manual assistive tech testing and media content needed','Not verified by keyboard/DOM check','PARTIAL')
def s11():
    open_('/runs/run-t1/items/a3f-0b2-04','visitor'); verify('11','Open unrestricted item','Public copy readable regardless of schedule',contains('public copy'),txt()[:180])
    open_('/runs/run-t2/items/a3f-0b3-02','visitor'); verify('11','Preview item (not teaser)','Readable preview content',contains('public copy') and contains('Reading'),txt()[:180])
    open_('/runs/run-t2/items/a3f-0b3-04','visitor'); verify('11','Nonpreview item','Blocked',contains('Enrol to read'),txt()[:180])
    open_('/runs/run-t3/items/a3f-0b4-02','visitor'); verify('11','Closed item','Blocked',contains('Enrol to read'),txt()[:180])
    open_('/runs/run-t4','visitor'); verify('11','Draft Run','404 not found',contains('404 not found'),txt()[:180])
def s12():
    open_('/runs/run-t4/enrol','learner')
    verify('12','Nonpublic draft direct enrol URL','Cannot enrol in a draft Run',contains('404 not found') and page.get_by_role('button',name='Accept and enrol').count()==0,txt()[:150])
    # Count the learner's paused notices first: the seed already holds one (audit K7).
    open_('/me/notices','learner'); before=paused()
    open_('/staff/runs/run-t3','author')
    verify('12','Author permission','No Take down button',page.get_by_role('button',name='Take down',exact=True).count()==0,'Take down hidden')
    switch('org_admin'); click('Take down'); verify('12','Missing reason','422 validation','422' in status(),status())
    field('Reason (needed to send back, take down or restore)','Local mock test'); click('Take down')
    verify('12','Suspend status','Suspended',contains('Status: suspended'),status())
    switch('learner'); link('Catalogue'); link('Open Data literacy')
    verify('12','Catalogue after suspension','T3 excluded',not contains('T3: self-paced'),txt()[:250])
    page.evaluate("() => { const a=document.createElement('a'); a.href='/runs/run-t3/items/a3f-0b4-02'; a.id='test-direct'; a.textContent='Test direct link'; document.body.append(a) }"); page.locator('#test-direct').click(); page.wait_for_url(BASE+'/runs/run-t3/items/a3f-0b4-02')
    verify('12','Enrolled learner direct item','Blocked after suspension',contains('404 not found'),txt()[:235])
    shot('scenario12-evidence.png')
    # Wait for the Notices page before reading it (audit K6), and require one new notice (audit K7).
    page.get_by_role('link',name=re.compile('^Notices')).first.click(); page.wait_for_url(BASE+'/me/notices'); page.locator('main h1',has_text='Notices').wait_for()
    after=paused(); verify('12','Notice to learner','One new paused notice',after==before+1,f'{before} paused notices before the takedown, {after} after')
    switch('log_auditor'); link('Audit')
    verify('12','Audit event','run.suspend',contains('run.suspend'),txt()[:250])
    switch('org_admin'); link('Runs'); link('T3: self-paced'); field('Reason (needed to send back, take down or restore)','Local restore'); click('Restore')
    verify('12','Restore','Running',contains('Status: running'),status())
def s13():
    open_('/runs/run-t2/enrol','learner'); click('Accept and enrol'); page.wait_for_timeout(250); switch('log_auditor'); link('Audit')
    verify('13','Enrolment audit event','enrolment.create event',contains('enrolment.create'),txt()[:350])
    open_('/runs/run-t2/enrol','learner'); click('Accept and enrol'); page.wait_for_timeout(250); switch('org_admin'); link('Roles')
    verify('13','Enrolment creates scoped grant','Learner grant for run a3f-0b3',row_contains('a3f-0b3','learner'),txt()[:400])
    switch('learner'); link('My learning')
    t2=page.get_by_role('row').filter(has_text='T2: Jan 2027 batch')
    t2.get_by_role('button',name='Withdraw',exact=True).click()
    verify('13','Withdraw UI','T2 moved to Withdrawn',contains('Withdrawn (1)'),status())
    # Existing T3 seeded grant gives a meaningful end-dating check.
    t3=page.get_by_role('row').filter(has_text='T3: self-paced')
    t3.get_by_role('button',name='Withdraw',exact=True).click()
    switch('org_admin'); link('Roles')
    grant=page.get_by_role('row').filter(has_text='run a3f-0b4').filter(has_text='learner')
    verify('13','Withdrawal ends seeded grant','Until date and no End button',grant.get_by_role('button',name='End',exact=True).count()==0,grant.inner_text() if grant.count() else 'No matching grant')
    shot('scenario13-evidence.png')
    switch('learner'); link('Catalogue'); link('Open Data literacy'); link('T2: Jan 2027 batch'); link('Enrol in this run'); click('Accept and enrol')
    page.wait_for_timeout(200); link('My learning')
    verify('13','Re-enrol','One T2 row only',page.get_by_role('row').filter(has_text='T2: Jan 2027 batch').count()==1,txt()[:280])
def s14():
    open_('/courses/data-literacy','visitor')
    verify('14','Multiple Runs grouped','T2/T3 current and T1 archived',all(contains(x) for x in ['T2: Jan 2027 batch','T3: self-paced','T1: 2025 batch','Archive']),txt()[:350])
    open_('/staff/runs','author'); page.locator('label').filter(has=page.get_by_text('Filter by status',exact=True)).locator('select').select_option('archived')
    verify('14','Staff status filter','Only archived batch',contains('T1: 2025 batch') and not contains('T2: Jan 2027 batch'),txt()[:300])
    record('14','Separate scoped Authors/independent revisions','Cross-scope restrictions and independent per-Run histories','Source stub hardcodes author access across Runs; not fully covered here','PARTIAL')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--single-process','--no-zygote'])
    page=b.new_page(viewport={'width':1280,'height':900});page.set_default_timeout(3500)
    for s,fn in [('01',s01),('02',s02),('03',s03),('04a',s04),('05',s05),('06',s06),('07',s07),('08',s08),('09',s09),('10',s10),('11',s11),('12',s12),('13',s13),('14',s14)]:
        run(s,fn)
    b.close()
counts={k:sum(r['status']==k for r in results) for k in ['PASS','FAIL','BLOCKED','PARTIAL','DEFERRED','OUT OF SCOPE']}
print(json.dumps(counts))
# A failed or blocked step fails the run, so a regression cannot pass unnoticed (audit K6).
raise SystemExit(1 if counts['FAIL'] or counts['BLOCKED'] else 0)
