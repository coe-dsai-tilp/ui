"""UI-only browser regression with simulated API responses, NOT a live DB test.
Start npm run dev:api, set UI_BASE if needed, install Python Playwright.
"""
import os, json, re, shutil
from playwright.sync_api import sync_playwright, expect
BASE = os.getenv('UI_BASE', 'http://localhost:5173')
CHROME = os.getenv('CHROMIUM') or shutil.which('chromium') or None
run = {'id':'run-a','short':'aa-001','name':'Run A','status':'running','course':{'id':'course-a','title':'Course A'},'org':{'id':'org-a','name':'Org A'},'starts_at':None,'ends_at':None,'enrol_opens_at':None,'enrol_closes_at':None,'capacity':5,'access_mode':'open','access_audience':'all','current_rev':1}
user = {'id':'user-a','display_name':'Demo','email':'demo@example.test','status':'active','onboarding':{'finished':True},'grants':[]}
held = [{'permission':'run.write','scope':{'type':'course','id':'course-a'}}]
enrol = {'id':'enrol-a','status':'enrolled','run':{'id':'run-a','name':'Run A','short':'aa-001'},'progress_summary':{'done':0,'total':1}}
item = {'item_id':'item-a','title':'Future item','flags':{},'read':{'allowed':False,'reason':'not-yet-available','available_from':'2027-01-01'}}
patch_calls=[]
state={'user':user,'held':held,'run':run,'etag':None}
def mock(route):
    req=route.request; path=req.url.split('/api/v1',1)[1].split('?',1)[0]
    headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'GET,POST,PUT,PATCH,OPTIONS','Access-Control-Expose-Headers':'ETag'}
    if req.method=='OPTIONS': route.fulfill(status=204,headers=headers); return
    if req.method=='PATCH': patch_calls.append(req.headers)
    if path=='/users/me': obj=state['user']
    elif path=='/users/me/permissions': obj={'items':state['held']}
    elif path=='/runs/run-a':
        obj=state['run']
        if state['etag']: headers['ETag']=state['etag']
    elif path=='/enrolments/enrol-a':obj=enrol
    elif path=='/runs/run-a/items':obj={'items':[item]}
    elif path in ['/users/me/enrolments','/users/me/completed-courses','/users/me/withdrawals','/enrolments/enrol-a/progress','/courses','/runs']:obj={'items':[],'next_cursor':None}
    else: route.fulfill(status=404,headers=headers,content_type='application/json',body='{"title":"Not found"}'); return
    route.fulfill(status=200,headers=headers,content_type='application/json',body=json.dumps(obj))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME, args=['--no-sandbox','--single-process'] if CHROME else [])
    pg=b.new_page()
    pg.route('**/api/v1/**',mock)
    pg.goto(BASE+'/')
    expect(pg.get_by_text('No course matches.')).to_be_visible()
    result=pg.evaluate('''async () => {
      const c = await import('/src/lib/api/client.ts');
      const s = await import('/src/lib/api/session.svelte.ts');
      const original = window.fetch;
      const checks = [];
      const assert = (v, label) => { if (!v) throw Error(label); checks.push(label); };
      const json = (obj,status=200) => new Response(JSON.stringify(obj),{status,headers:{'Content-Type':'application/json'}});
      try {
        let finish;
        window.fetch = () => new Promise(resolve => {finish=resolve;});
        c.setToken('dev:first');
        const old = c.get('/old').catch(e => e);
        c.setToken('dev:second');
        finish(json({title:'old 401'},401));
        await old;
        assert(c.token()==='dev:second','old 401 cannot clear new token');
        const stale = c.get('/old').catch(e => e);
        c.setToken('dev:third'); finish(json({id:'old'}));
        assert((await stale).title==='Request superseded','old success cannot be consumed');
        const guard=c.latestRead(); const before=guard.start(); const after=guard.start();
        assert(!before() && after(),'newer read invalidates older read');
        guard.invalidate(); assert(!after(),'route cleanup invalidates pending read');
        let signInFinish;
        window.fetch = () => new Promise(resolve => {signInFinish=resolve;});
        const signIn = s.signIn('slow');
        s.signOut();
        signInFinish(json({id:'slow',status:'active',onboarding:{finished:true}}));
        assert(!(await signIn) && s.session.me===null && c.token()===null,'late sign-in cannot resurrect a signed-out account');
        c.setToken('dev:retry');
        const keys=[]; let calls=0;
        window.fetch=async (_url,opt)=>{keys.push(opt.headers['Idempotency-Key']);calls++;
          if(calls===1) throw Error('lost response');
          if(calls===2) return json({title:'Running',type:'https://commons.example/problems/idempotency-in-progress'},409);
          return json({id:'e'});
        };
        await c.post('/runs/a/enrolments').catch(e=>e);
        await c.post('/runs/a/enrolments').catch(e=>e);
        await c.post('/runs/a/enrolments');
        await c.post('/runs/a/enrolments');
        assert(keys[0]===keys[1] && keys[1]===keys[2] && keys[3]!==keys[2],'uncertain retry reuses key; definitive response rotates it');
        calls=0; keys.length=0;
        window.fetch=async (_url,opt)=>{keys.push(opt.headers['Idempotency-Key']);calls++;if(calls===1) throw Error('lost');return json({id:'e'});};
        await c.post('/runs/a/enrolments').catch(e=>e);
        await c.post('/enrolments/e/withdraw');
        await c.post('/runs/a/enrolments');
        assert(keys[0]!==keys[2],'intervening mutation starts a new intent, not old response replay');
        calls=0;
        window.fetch=async ()=>json({items:[++calls],next_cursor:calls===1?'next':null});
        assert(JSON.stringify(await c.all('/list'))==='[1,2]','normal pagination returns all pages');
        window.fetch=async ()=>json({items:[1],next_cursor:'repeat'});
        assert((await c.all('/list').catch(e=>e)).title==='Incomplete results','repeated cursor visibly fails');
        let n=0;window.fetch=async ()=>json({items:[1],next_cursor:String(++n)});
        assert((await c.all('/list',2).catch(e=>e)).title==='Incomplete results','page cap does not silently truncate');
        window.fetch=async ()=>json({items:[1],next_cursor:null,truncated:true});
        assert((await c.all('/list').catch(e=>e)).title==='Incomplete results','truncated server list is not shown as complete');
        c.setToken('dev:scope');
        window.fetch=async url=>String(url).includes('permissions')?json({items:[{permission:'run.write',scope:{type:'course',id:'course-a'}}]}):json({id:'u',status:'active',onboarding:{finished:true}});
        await s.load();
        const good={id:'a',course:{id:'course-a'},org:{id:'org-a'}};
        const bad={...good,course:{id:'course-b'}};
        assert(s.may('run.write',good)&&!s.may('run.write',bad),'course permission matches only its course');
        window.fetch=async ()=>json({title:'Unauthorized'},401);
        await c.get('/rejected').catch(e=>e);
        assert(c.token()===null && s.session.me===null && s.session.error.includes('401'),'current login 401 clears session and shows reason');
        s.signOut();
        return checks;
      } finally {window.fetch=original;c.setToken(null);}
    }''')
    for check in result: print('PASS:',check,flush=True)
    pg.evaluate("sessionStorage.setItem('api-token','dev:demo')")
    pg.goto(BASE+'/staff/runs/run-a')
    expect(pg.get_by_role('heading',name='Manage: Run A')).to_be_visible()
    expect(pg.get_by_role('button',name='Save',exact=True)).to_be_disabled()
    assert not patch_calls
    print('PASS: staff save is disabled without ETag',flush=True)
    state['etag']='"demo-etag"'
    pg.reload()
    expect(pg.get_by_role('button',name='Save',exact=True)).to_be_enabled()
    pg.get_by_label('Name').fill('Run edited')
    pg.get_by_role('button',name='Save',exact=True).click()
    expect(pg.get_by_text('Saved.',exact=True)).to_be_visible(timeout=10000)
    assert patch_calls and patch_calls[-1].get('if-match')=='"demo-etag"'
    print('PASS: staff save sends If-Match',flush=True)
    state['held']=[{'permission':'run.write','scope':{'type':'course','id':'other'}}]
    pg.reload()
    expect(pg.get_by_role('heading',name='403 forbidden')).to_be_visible()
    expect(pg.get_by_role('button',name='Save',exact=True)).to_have_count(0)
    print('PASS: unrelated staff scope cannot display edit form',flush=True)
    state['held']=[]
    pg.goto(BASE+'/me/enrolments/enrol-a')
    expect(pg.get_by_role('button',name='Mark Future item done')).to_be_disabled()
    expect(pg.get_by_text('Opens 2027-01-01')).to_be_visible()
    expect(pg.get_by_role('button',name='Mark complete',exact=True)).to_be_enabled()
    print('PASS: unavailable item disabled, explicit completion still available',flush=True)
    state['user']={**user,'status':'suspended'}
    pg.reload()
    expect(pg.get_by_role('heading',name='403 user-suspended')).to_be_visible()
    expect(pg.get_by_role('button',name='Mark complete',exact=True)).to_have_count(0)
    print('PASS: suspended account cannot see progress mutation controls',flush=True)
    b.close()
print('PASS: all simulated UI hardening checks')
