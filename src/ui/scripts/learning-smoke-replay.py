"""Replay the repository's existing smoke expectations with Playwright.
Run against a built preview at UI_BASE. CHROMIUM may name a browser; otherwise chromium on
the path is used, or Playwright's own Chromium.
"""
import ast, json, os, re, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
base=os.environ.get('UI_BASE','http://127.0.0.1:4399')
source=Path(__file__).with_name('smoke.js').read_text()
# smoke.js has // comments and an optional 4th field 'absent' (text that must not appear).
block=re.search(r'const routes = (\[.*?\n\]);',source,re.S).group(1)
routes=ast.literal_eval('\n'.join(line for line in block.splitlines() if not line.strip().startswith('//')))
results=[]; errors=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--single-process','--no-zygote'])
    page=b.new_page(); page.on('pageerror',lambda e: errors.append(str(e)))
    for path,persona,expected,*mode in routes:
        absent=mode==['absent']
        page.goto(base+path+'?as='+persona)
        page.locator('header select').wait_for()
        page.locator('main').wait_for()
        if not absent:
            try: page.wait_for_function('(word) => document.documentElement.outerHTML.includes(word)',expected,timeout=2500)
            except Exception: pass
        else: page.wait_for_timeout(300)
        html=page.content()
        ok=(expected not in html) if absent else (expected in html)
        results.append({'route':path,'persona':persona,'expected':expected,'absent':absent,'pass':ok})
        print('PASS' if ok else 'FAIL',path,persona,('no ' if absent else '')+expected,flush=True)
    b.close()
print(json.dumps({'checks':results,'page_errors':errors},indent=2))
print(f"{sum(x['pass'] for x in results)}/{len(results)} PASS; {len(errors)} page errors")
raise SystemExit(not all(x['pass'] for x in results) or bool(errors))
