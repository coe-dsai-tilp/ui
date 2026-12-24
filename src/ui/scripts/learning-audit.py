"""Browser regression for U1,U2,U3,U4,U15,U38,U39,U40, against a running UI preview.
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
def hidden_routes():
    for route in ('/runs/run-t4','/runs/run-t4/enrol','/runs/run-t4/items/a3f-0b5-01','/runs/run-t5','/runs/run-t5/enrol'):
        open_(route,'learner')
        check('U2/U4',route+' generic refusal', '404 not found' in main() and not any(x in main()+title() for x in ['T4: draft','T5: awaiting review','Accept and enrol','Welcome']), main()[:140])
    open_('/runs/run-t4','author'); check('U4','author can see draft','T4: draft' in main(),main()[:120])
    open_('/runs/run-t2/enrol','learner'); check('U2','valid run offers enrolment',button('Accept and enrol').count()==1,main()[:120])
def lifecycle():
    open_('/runs/run-t2/enrol','learner'); click('Accept and enrol'); page.wait_for_url(BASE+'/runs/run-t2')
    nav('/me'); before=row('T2: Jan 2027 batch').get_by_role('link',name='T2: Jan 2027 batch').get_attribute('href')
    check('U3','new enrolment visible', '0 of 4 done' in row('T2: Jan 2027 batch').inner_text(),before)
    role('org_admin'); nav('/staff/roles'); check('U3','active learner grant',row('run a3f-0b3').filter(has_text='learner').get_by_role('button',name='End').count()==1,row('run a3f-0b3').all_inner_texts())
    check('U3','enrolment.create audited',any('enrolment.create' in x and 'run-t2' in x for x in audit_rows('enrolment.create')))
    check('U3','role.grant audited',any('role.grant' in x and 'run-t2' in x for x in audit_rows('role.grant')))
    role('learner'); nav('/runs/run-t2/enrol'); check('U39','duplicate enrol option absent','Already enrolled' in main() and button('Accept and enrol').count()==0,main())
    nav('/runs/run-t2/items/a3f-0b3-02'); click('Mark done'); nav('/me'); check('U15','dashboard sync','1 of 4 done' in row('T2: Jan 2027 batch').inner_text(),row('T2: Jan 2027 batch').inner_text())
    row('T2: Jan 2027 batch').get_by_role('button',name='Withdraw').click()
    check('U3','withdrawn keeps progress','1 of 4 done' in row('T2: Jan 2027 batch').inner_text(),row('T2: Jan 2027 batch').inner_text())
    role('org_admin'); nav('/staff/roles'); check('U3','grant ended',row('run a3f-0b3').filter(has_text='learner').get_by_role('button',name='End').count()==0,row('run a3f-0b3').all_inner_texts())
    check('U3','withdrawal audited',any('enrolment.withdraw' in x and 'run-t2' in x for x in audit_rows('enrolment.withdraw')))
    check('U3','grant revoke audited',any('role.revoke' in x and 'run-t2' in x for x in audit_rows('role.revoke')))
    role('learner'); nav('/runs/run-t2/enrol'); click('Accept and enrol'); page.wait_for_url(BASE+'/runs/run-t2'); nav('/me')
    after=row('T2: Jan 2027 batch').get_by_role('link',name='T2: Jan 2027 batch').get_attribute('href')
    check('U40','reactivation same enrolment and preserved progress',before==after and '1 of 4 done' in row('T2: Jan 2027 batch').inner_text(),after)
    check('U40','reactivation audit includes current joined_rev',any('enrolment.reactivate' in x and '"joined_rev":2' in x for x in audit_rows('enrolment.reactivate')))
    role('org_admin'); nav('/staff/roles'); check('U3','exactly one active grant after reactivation',row('run a3f-0b3').filter(has_text='learner').get_by_role('button',name='End').count()==1,row('run a3f-0b3').all_inner_texts())
def suspension():
    open_('/staff/runs/run-t3','org_admin')
    field('Reason (needed to send back, take down or restore)','UI regression'); click('Take down')
    role('learner'); nav('/runs/run-t3'); check('U1/U4','suspended run generic 404','404 not found' in main() and 'T3: self-paced' not in main()+title(),main())
    nav('/runs/run-t3/items/a3f-0b4-02'); check('U1','direct item blocked','404 not found' in main() and button('Mark done').count()==0 and 'Reading a chart' not in main()+title(),main())
    nav('/me/enrolments/enr-1'); check('U1','direct progress blocked',button('Mark complete').count()==0 and '404' in main(),main())
    role('org_admin'); nav('/staff/runs/run-t3'); field('Reason (needed to send back, take down or restore)','UI regression restore'); click('Restore')
    role('learner'); nav('/runs/run-t3/items/a3f-0b4-02'); check('U1','restore keeps progress','State: in_progress' in main() and button('Mark done').count()==1,main()[-200:])
def progress():
    open_('/runs/run-t3/items/a3f-0b4-02','learner'); click('Mark done'); click('Mark in progress')
    check('U15','backwards ignored','State: done' in main(), main()[-200:])
    nav('/me'); check('U15','summary updated','2 of 4 done' in row('T3: self-paced').inner_text(),row('T3: self-paced').inner_text())
    nav('/me/enrolments/enr-1'); check('U15','detail agrees','2 of 4 items done' in main(),main()[:140])
    nav('/runs/run-t3/items/a3f-0b4-04'); check('U39/U40','scheduled item no progress or duplicate Enrol CTA', 'Available from' in main() and button('Mark done').count()==0 and page.get_by_role('link',name='Enrol',exact=True).count()==0,main())
    nav('/runs/run-t2/enrol'); click('Accept and enrol'); page.wait_for_url(BASE+'/runs/run-t2'); nav('/runs/run-t2/items/a3f-0b3-02'); click('Mark done')
    role('minor'); nav('/runs/run-t2/enrol'); click('Accept and enrol'); page.wait_for_url(BASE+'/runs/run-t2'); nav('/runs/run-t2/items/a3f-0b3-02')
    check('U15','different learner separate state','State: not_started' in main(),main()[-200:]); click('Mark in progress')
    role('learner'); check('U15','first learner keeps done','State: done' in main(),main()[-200:])
    nav('/me'); row('T2: Jan 2027 batch').get_by_role('link',name='T2: Jan 2027 batch').click(); page.get_by_label('Also mark the 3 unfinished items done').check(); click('Mark complete')
    check('U15','bulk complete updates state and summary','completed' in main() and '4 of 4 items done' in main(),main()[:180])
def user_suspend():
    open_('/admin/users','platform_admin'); field('Reason','UI test'); click('Suspend')
    role('learner'); check('U38','learning nav hidden',page.get_by_role('link',name='My learning',exact=True).count()==0)
    nav('/me'); check('U38','direct learning denied','403 user-suspended' in main(),main())
    nav('/runs/run-t3/items/a3f-0b4-02'); check('U38','direct item denied','403 user-suspended' in main() and button('Mark done').count()==0,main())
    nav('/me/notices'); check('U38','account notice and grievance remain','Your account is suspended. Reason: UI test' in main() and page.get_by_role('link',name='Complain to the Grievance Officer').count()>0,main()[:300])
    check('U38','suspension audit',any('user.suspend' in x and 'UI test' in x for x in audit_rows('user.suspend')))
    role('platform_admin'); nav('/admin/users'); field('Reason','UI restore'); click('Unsuspend')
    check('U38','unsuspend audited',any('user.unsuspend' in x and 'UI restore' in x for x in audit_rows('user.unsuspend')))
    role('learner'); nav('/me'); check('U38','learning restored','T3: self-paced' in main(),main()[:180])
    nav('/me/privacy'); page.get_by_label('I want my account and personal data erased').check(); page.get_by_label('I understand this is irreversible and I cannot cancel it').check(); click('Delete my account'); nav('/me')
    check('U38','erasure-pending learning denied','403 user-suspended' in main(),main())
def visitor():
    open_('/runs/run-t2/enrol','visitor')
    check('U39','visitor sign in only',button('Accept and enrol').count()==0 and page.get_by_role('link',name='Sign in to enrol',exact=True).count()==1,main())
    page.get_by_role('link',name='Sign in to enrol',exact=True).click(); page.get_by_role('button',name='learner: Amazing Asha').click(); page.wait_for_url(BASE+'/runs/run-t2/enrol')
    check('U39','sign in returns to enrol',button('Accept and enrol').count()==1,main()[:120])
def schedule():
    open_('/staff/runs/run-t2','author'); select('Access mode','open'); select('Audience','run_auditor'); click('Save')
    role('minor'); nav('/runs/run-t2/items/a3f-0b3-04'); check('U40','auditor future item denied','Available from' in main() and 'A chart has axes' not in main(),main())
    role('author'); nav('/staff/runs/run-t2/revisions'); field('Revision note (what changed and why)','Earlier availability'); field('Start of Telling the story','2026-12-10T09:00'); click('Save schedule')
    check('U40','schedule history recorded','2026-12-10T09:00:00+05:30' in page.get_by_role('table',name='Item schedule history').inner_text(),page.get_by_role('table',name='Item schedule history').inner_text())
    role('minor'); nav('/runs/run-t2/items/a3f-0b3-04'); check('U40','auditor can read once started','Served as: gated' in main(),main()[:200])
    role('author'); nav('/staff/runs/run-t2/revisions'); check('U40','history persists after navigation','2026-12-10T09:00:00+05:30' in page.get_by_role('table',name='Item schedule history').inner_text())
    nav('/staff/runs/run-t3/revisions'); check('U40','schedule history isolated','2026-12-10T09:00:00+05:30' not in page.get_by_role('table',name='Item schedule history').inner_text())
def auto_complete():
    open_('/staff/runs/run-t3/revisions','author')
    field('Revision note (what changed and why)','Open final item')
    field('Start of Telling the story','2026-12-10T09:00'); click('Save schedule')
    role('learner')
    for item in ['02','03','04']:
        nav('/runs/run-t3/items/a3f-0b4-'+item); click('Mark done')
    nav('/me/enrolments/enr-1')
    check('U15','all items automatically complete enrolment','Status completed' in main() and '4 of 4 items done' in main() and button('Mark complete').count()==0,main()[:220])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--single-process','--no-zygote'])
    page=b.new_page(); page.set_default_timeout(5000); page.on('pageerror',lambda e: errors.append(str(e)))
    for name, fn in [('U2/U4',hidden_routes),('U3',lifecycle),('U1',suspension),('U15',progress),('U38',user_suspend),('U39',visitor),('U40',schedule),('U15',auto_complete)]:

        case(name,fn)
    b.close()
print(json.dumps({'checks':results,'page_errors':errors},indent=2))
print(f"{sum(r['result']=='PASS' for r in results)}/{len(results)} PASS; {len(errors)} page errors")
raise SystemExit(any(r['result']!='PASS' for r in results) or bool(errors))
