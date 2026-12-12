"""Targeted recheck: wait for real Seren7 boot handler before clicking. No retries of upstream requests."""
import json,time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ORIGIN='https://seren7-native-browser-pilot-br7n.onrender.com'
OUT=Path('search-receipts');OUT.mkdir(exist_ok=True)
result={'deployment':'c74b75e90ed59e626200662e7b3b5acc89466df9','status':'FAIL','stage':'boot','bootReady':False,'navigationSubmitted':False}
with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={'width':1440,'height':1000})
    page=context.new_page()
    try:
        start=time.monotonic()
        page.goto(ORIGIN,wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function("typeof document.querySelector('#railWeb')?.onclick === 'function'",timeout=60000)
        result['bootReady']=True
        result['bootMs']=round((time.monotonic()-start)*1000)
        result['stage']='browser open'
        page.locator('#railWeb').click()
        page.locator('.nb-shell').wait_for(timeout=15000)
        result['stage']='navigation'
        page.get_by_role('textbox',name='Website address').fill('https://www.google.com/search?q=Seren7+browser')
        start=time.monotonic()
        with page.expect_response(lambda r:r.url==ORIGIN+'/api/browser/interactive' and r.request.method=='POST',timeout=42000) as response:
            page.get_by_role('button',name='Go',exact=True).click()
            result['navigationSubmitted']=True
        r=response.value
        result['apiStatus']=r.status
        d=r.json()
        result['upstreamStatus']=d.get('httpStatus')
        result['errorCode']=d.get('error')
        result['elapsedMs']=round((time.monotonic()-start)*1000)
        page.wait_for_function("!document.querySelector('.nb-status').textContent.includes('Working in browser')",timeout=42000)
        result['uiStatus']=page.locator('.nb-status').inner_text()
        result['title']=page.locator('.nb-page h2').inner_text()
        result['host']=urlsplit(page.get_by_role('textbox',name='Website address').input_value()).hostname
        body=d.get('text','').lower()
        result['queryPresent']='seren7' in body
        result['challengeDetected']=any(x in body for x in ('unusual traffic','before you continue to google','verify you are human'))
        result['status']='PASS' if r.status==200 and result['upstreamStatus']==200 and result['host']=='www.google.com' and 'seren7' in result['title'].lower() and result['queryPresent'] and not result['challengeDetected'] else 'FAIL'
        result['stage']='complete'
    except Exception as exc:
        result['error']=type(exc).__name__+': '+str(exc)[:400]
    finally:
        try:page.screenshot(path=str(OUT/'search.png'))
        except Exception:pass
        (OUT/'receipt.json').write_text(json.dumps(result,indent=2))
        print('SEARCH_RECHECK '+json.dumps(result),flush=True)
        try:context.request.post(ORIGIN+'/api/browser/end',headers={'Origin':ORIGIN},timeout=10000)
        except Exception:pass
        browser.close()
if result['status']!='PASS':raise SystemExit(1)
