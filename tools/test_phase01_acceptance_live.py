"""One-shot hosted acceptance audit; no application code changes or access-key use."""
import hashlib
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ORIGIN='https://seren7-native-browser-pilot-br7n.onrender.com'
FIXTURE=ORIGIN+'/phase01-fixture.html'
OUT=Path('acceptance-receipts');OUT.mkdir(exist_ok=True)
records=[]
def record(name,passed,scope,detail=''):
    row={'name':name,'status':'PASS' if passed else 'FAIL','scope':scope,'detail':str(detail)[:300]}
    records.append(row)
    print(json.dumps(row),flush=True)
def verify(name,predicate,scope='hosted UI / controlled publisher fixture',detail=''):
    record(name,bool(predicate),scope,detail)
def save():
    (OUT/'receipt.json').write_text(json.dumps({'deployment':'c74b75e90ed59e626200662e7b3b5acc89466df9','origin':ORIGIN,'tests':records,'passed':sum(r['status']=='PASS' for r in records),'failed':sum(r['status']=='FAIL' for r in records),'notTested':['actual microphone audio recognition','unrestricted publisher compatibility','multi-user capacity and long-run stress','independent network-isolation penetration audit']},indent=2))
with sync_playwright() as p:
    browser=p.chromium.launch()
    def create():
        ctx=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
        ctx.add_init_script("""window.SerenVoiceFixture=class {start(){this.onresult?.({results:[[{transcript:window.__voiceFixtureText}]]});this.onend?.()} abort(){this.onend?.()}};window.SpeechRecognition=window.SerenVoiceFixture;window.webkitSpeechRecognition=window.SerenVoiceFixture;""")
        page=ctx.new_page();page.set_default_timeout(45000)
        page.goto(ORIGIN,wait_until='domcontentloaded',timeout=90000)
        page.locator('#railWeb').click();page.locator('.nb-shell').wait_for()
        return ctx,page
    def end(ctx):
        try:ctx.request.post(ORIGIN+'/api/browser/end',headers={'Origin':ORIGIN},timeout=10000)
        except Exception:pass
        ctx.close()
    def settle(page):
        page.wait_for_function("!document.querySelector('.nb-status').textContent.includes('Working in browser')",timeout=42000)
        return page.locator('.nb-status').inner_text()
    def go(page,url):
        page.get_by_role('textbox',name='Website address').fill(url)
        start=time.monotonic()
        page.get_by_role('button',name='Go',exact=True).click()
        status=settle(page)
        return status,round((time.monotonic()-start)*1000)
    def live(page):
        status=settle(page)
        assert 'Live browser' in status,status
        return status
    def original(page):
        page.get_by_role('button',name='Original',exact=True).click()
    def intelligence(page):
        page.get_by_role('button',name='Intelligent',exact=True).click()
    def frame_click(page,x,y):
        img=page.locator('.nb-live-frame');img.scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('.nb-live-frame')?.naturalWidth===960")
        box=img.bounding_box()
        img.click(position={'x':1+x*(box['width']-2)/960,'y':1+y*(box['height']-2)/640})
        live(page)
    ctx=None
    try:
        ctx,page=create()
        raw=ctx.request.get(ORIGIN+'/js/native-browser.mjs').body()
        git_hash=hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()
        verify('deployed browser module matches tested commit',git_hash=='cb70eb23c729b2317e2761c13ca4f01ef16494b4','live deployment identity',git_hash)
        verify('no manual access key',page.locator('.nb-shell input[type=password]').count()==0 and 'Pilot access key' not in page.locator('.nb-shell').inner_text())
        for label,cmd,origin in [
            ('cross-origin request rejected',{'op':'navigate','tab':'1','url':FIXTURE},'https://untrusted.example'),
            ('private address rejected',{'op':'navigate','tab':'1','url':'https://127.0.0.1/'},ORIGIN),
            ('arbitrary code command rejected',{'op':'evaluate','tab':'1'},ORIGIN)]:
            r=ctx.request.post(ORIGIN+'/api/browser/interactive',headers={'Origin':origin},data=cmd)
            verify(label,r.status==(403 if 'cross-origin' in label else 400),'live security API','HTTP '+str(r.status))
        status,ms=go(page,FIXTURE)
        verify('keyless fixture navigation HTTP 200','HTTP 200' in status,detail=f'{ms} ms; {status}')
        assert 'HTTP 200' in status,status
        c=[x for x in ctx.cookies() if x['name']=='__Host-seren-browser']
        verify('automatic secure session cookie',len(c)==1 and c[0]['httpOnly'] and c[0]['secure'] and c[0]['sameSite']=='Strict','live session')
        original(page)
        verify('Original lens in-app viewport',page.locator('.nb-live-frame').is_visible() and not page.locator('.nb-page a[target=_blank]').count())
        page.screenshot(path=str(OUT/'01-original.png'))
        frame_click(page,110,120)
        intelligence(page)
        verify('publisher button changes DOM','Real interaction passed' in page.locator('.nb-page pre').text_content())
        verify('Intelligent lens summarizes same DOM','Source-grounded summary' in page.locator('.nb-intelligence').inner_text())
        with page.expect_download() as download:page.get_by_role('button',name='Export page evidence').click()
        data=json.loads(Path(download.value.path()).read_text())
        verify('evidence export matches live page',data['url']==FIXTURE and 'Real interaction passed' in data['text'] and 'jpeg' not in data and 'summary' in data)
        page.screenshot(path=str(OUT/'02-intelligent.png'))
        original(page);frame_click(page,110,190)
        page.get_by_role('textbox',name='Text for focused webpage field').fill('Seren7 acceptance test')
        page.get_by_role('button',name='Type',exact=True).click();live(page);intelligence(page)
        verify('native text input changes DOM','Seren7 acceptance test' in page.locator('.nb-page pre').text_content())
        original(page);before=page.locator('.nb-live-frame').get_attribute('src')
        page.get_by_role('button',name='↓ Scroll').click();live(page)
        verify('scroll changes viewport',page.locator('.nb-live-frame').get_attribute('src')!=before)
        page.get_by_role('button',name='↑ Scroll').click();live(page)
        frame_click(page,120,288)
        verify('publisher link navigates',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE+'?second=1')
        page.get_by_role('button',name='Back',exact=True).click();live(page)
        verify('native back',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE)
        page.get_by_role('button',name='Forward',exact=True).click();live(page)
        verify('native forward',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE+'?second=1')
        page.get_by_role('button',name='Reload live document').click();live(page)
        verify('native reload',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE+'?second=1' and 'HTTP 200' in page.locator('.nb-status').inner_text())
        page.get_by_role('button',name='New browser tab').click();status,_=go(page,FIXTURE)
        verify('second independent tab',page.locator('.nb-tab').count()==2 and 'HTTP 200' in status)
        page.locator('.nb-tab').first.locator('button').first.click()
        verify('first tab retains address',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE+'?second=1')
        page.get_by_role('button',name='Bookmark address').click()
        verify('session bookmark',page.get_by_role('button',name='Bookmark address').get_attribute('aria-pressed')=='true')
        page.evaluate("window.__voiceFixtureText='intelligent'")
        page.get_by_role('button',name='Voice',exact=True).click()
        verify('voice transcript routes to Intelligent lens',page.get_by_role('button',name='Intelligent',exact=True).get_attribute('aria-pressed')=='true','simulated speech transcript, not real microphone')
        page.evaluate("window.__voiceFixtureText='original'")
        page.get_by_role('button',name='Voice',exact=True).click()
        verify('voice transcript routes to Original lens',page.get_by_role('button',name='Original',exact=True).get_attribute('aria-pressed')=='true','simulated speech transcript, not real microphone')
        page.set_viewport_size({'width':390,'height':844})
        page.locator('.nb-live-frame').scroll_into_view_if_needed()
        box=page.locator('.nb-live-frame').bounding_box()
        verify('mobile viewport remains within screen',box is not None and box['x']>=-1 and box['x']+box['width']<=391,'hosted responsive UI (390px viewport)',box)
        page.screenshot(path=str(OUT/'03-mobile.png'))
        page.set_viewport_size({'width':1440,'height':1000})
        page.get_by_role('button',name='End browser session').click()
        verify('explicit session close clears viewport',page.locator('.nb-live-frame').count()==0,'live session')
    except Exception as exc:
        record('controlled hosted journey completed',False,'hosted UI / controlled publisher fixture',type(exc).__name__+': '+str(exc))
        if ctx:
            try:page.screenshot(path=str(OUT/'fixture-failure.png'))
            except Exception:pass
    finally:
        if ctx:end(ctx)
        save()
    # Independent fresh sessions, one ordinary navigation per public test.
    # Google query test is ordinary public navigation, no challenge bypass.
    for i,(name,url,expected_host,title_pred) in enumerate([
        ('Google homepage redirect','https://google.com/','www.google.com',lambda t:t.strip().lower()=='google'),
        ('Google public search results','https://www.google.com/search?q=Seren7+browser','www.google.com',lambda t:'google' in t.lower() and 'seren7' in t.lower()),
        ('Wikipedia public homepage','https://www.wikipedia.org/','www.wikipedia.org',lambda t:'wikipedia' in t.lower()),
    ],4):
        time.sleep(5.2)
        ctx=None
        try:
            ctx,page=create();status,ms=go(page,url)
            actual=page.get_by_role('textbox',name='Website address').input_value()
            title=page.locator('.nb-page h2').inner_text()
            from urllib.parse import urlsplit
            passed='HTTP 200' in status and urlsplit(actual).hostname==expected_host and title_pred(title)
            if passed:
                intelligence(page)
                body=page.locator('.nb-page pre').text_content()
                if name.startswith('Google'):passed=not any(s in body.lower() for s in ('unusual traffic','before you continue to google','verify you are human'))
                if name=='Google public search results':passed=passed and 'seren7' in body.lower()
            verify(name,passed,'actual external website',f'{ms} ms; {status}; title={title}; host={urlsplit(actual).hostname}')
            page.screenshot(path=str(OUT/(str(i)+'-public-site.png')))
        except Exception as exc:
            record(name,False,'actual external website',type(exc).__name__+': '+str(exc))
        finally:
            if ctx:end(ctx)
            save()
    browser.close()
save()
print('ACCEPTANCE_TOTAL '+json.dumps({'passed':sum(r['status']=='PASS' for r in records),'failed':sum(r['status']=='FAIL' for r in records),'total':len(records)}),flush=True)
if any(r['status']=='FAIL' for r in records):raise SystemExit(1)
