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
    (OUT/'receipt.json').write_text(json.dumps({'deployment':'cde40ccd40032cf69d37a6335c590b492c6c4799','origin':ORIGIN,'tests':records,'passed':sum(r['status']=='PASS' for r in records),'failed':sum(r['status']=='FAIL' for r in records),'notTested':['actual microphone audio recognition','unrestricted publisher compatibility','multi-user simultaneous Browse success (one-session pilot), long-run stress','Google query not retried after documented upstream HTTP 429','independent network-isolation penetration audit']},indent=2))
with sync_playwright() as p:
    browser=p.chromium.launch()
    def create():
        ctx=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True,service_workers='block')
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
        verify('deployed browser module matches tested commit',git_hash=='d175741570c24392f11656483ad48a0f7de31da2','live deployment identity',git_hash)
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
        # A second user cannot hijack the occupied free browser; Fetch is independent.
        other=browser.new_context()
        try:
            denied=other.request.post(ORIGIN+'/api/browser/interactive',headers={'Origin':ORIGIN},data={'op':'navigate','tab':'1','url':FIXTURE},timeout=30000)
            verify('second browser safely refused while first owns slot',denied.status==429 and denied.json().get('error')=='free_browser_session_busy','live two-context capacity boundary',denied.status)
            read=other.request.post(ORIGIN+'/api/browser/fetch',headers={'Origin':ORIGIN},data={'url':FIXTURE},timeout=30000)
            rd=read.json()
            verify('Fetch works while another user occupies Browse',read.ok and rd.get('engine')=='fetch' and rd.get('httpStatus')==200 and bool(rd.get('text')),'actual independent Fetch',str(read.status))
            verify('Fetch allocates no browser cookie',not any(x['name']=='__Host-seren-browser' for x in other.cookies()),'live isolation')
        finally:other.close()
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
    # Separate fresh, mobile-sized Search -> Fetch -> evidence journey, no fake provider.
    time.sleep(5.2)
    ctx=None
    try:
        ctx,page=create()
        page.set_viewport_size({'width':390,'height':844})
        query='NASA James Webb Space Telescope scientific instruments'
        started=time.monotonic()
        page.get_by_role('textbox',name='Website address').fill(query)
        with page.expect_response(lambda r: '/api/research?' in r.url,timeout=30000) as search:
            page.get_by_role('button',name='Go',exact=True).click()
        response=search.value; data=response.json()
        verify('actual general web Exa search on mobile',response.ok and data.get('provider')=='Exa Search' and 0<len(data.get('results',[]))<=8,'actual Exa API through UI',f'{round((time.monotonic()-started)*1000)} ms; {response.status}; count={len(data.get("results",[]))}')
        assert response.ok and data.get('provider')=='Exa Search' and data.get('results'),str(response.status)
        panel=page.locator('.nb-search-recovery')
        panel.get_by_role('button',name='Read source in Seren7').first.wait_for()
        verify('mobile source cards label Exa correctly',panel.get_by_text('Exa Search',exact=True).count()==len(data['results']))
        verify('mobile Search does not allocate Browse session',not any(x['name']=='__Host-seren-browser' for x in ctx.cookies()))
        verify('mobile search panel fits viewport',page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),'responsive 390px mobile UI')
        page.screenshot(path=str(OUT/'06-mobile-exa.png'))
        started=time.monotonic()
        cached=ctx.request.get(ORIGIN+'/api/research',params={'q':query},timeout=30000)
        cd=cached.json()
        verify('live cache returns identical results',cached.ok and cd.get('cached') is True and cd.get('results')==data['results'],'live cached API',f'{round((time.monotonic()-started)*1000)} ms')
        source=next((x for x in data['results'] if x['url'].startswith('https://science.nasa.gov/')),data['results'][0])
        card=panel.locator('article').filter(has=page.get_by_role('heading',name=source['title'],exact=True)).first
        started=time.monotonic()
        with page.expect_response(lambda r: r.url==ORIGIN+'/api/browser/fetch',timeout=30000) as fetch:
            card.get_by_role('button',name='Read source in Seren7').click()
        fr=fetch.value; fd=fr.json();settle(page)
        verify('actual returned source independently fetched',fr.ok and fd.get('engine')=='fetch' and fd.get('httpStatus')==200 and fd.get('requestedUrl')==source['url'] and len(fd.get('text',''))>100,'actual external publisher',f'{round((time.monotonic()-started)*1000)} ms; {fr.status}; {source["url"]}')
        assert fr.ok and fd.get('text'),str(fr.status)
        verify('fetched source visible on mobile',page.locator('.nb-read-text').is_visible())
        page.screenshot(path=str(OUT/'07-mobile-fetch.png'))
        with page.expect_download() as download:page.get_by_role('button',name='Export page evidence').click()
        exported=json.loads(Path(download.value.path()).read_text())
        verify('Fetch evidence export exact source and text',exported.get('engine')=='fetch' and exported.get('url')==fd.get('url') and exported.get('text')==fd.get('text') and 'jpeg' not in exported and bool(exported.get('summary')))
        verify('Fetch remains independent of browser cookie',not any(x['name']=='__Host-seren-browser' for x in ctx.cookies()))
    except Exception as exc:
        record('mobile search and fetch journey completed',False,'actual hosted Exa and external Fetch',type(exc).__name__+': '+str(exc))
        if ctx:
            try:page.screenshot(path=str(OUT/'mobile-search-failure.png'))
            except Exception:pass
    finally:
        if ctx:end(ctx)
        save()
    # Targeted real e-commerce compatibility. Never count text-only Fetch as Browse.
    time.sleep(5.2)
    ctx=None
    try:
        ctx,page=create()
        target='https://kireibd.com/'
        page.get_by_role('textbox',name='Website address').fill(target)
        start=time.monotonic()
        with page.expect_response(lambda r:r.url==ORIGIN+'/api/browser/interactive' and r.request.method=='POST',timeout=45000) as nav:
            page.get_by_role('button',name='Go',exact=True).click()
        resp=nav.value;d=resp.json();status=settle(page)
        ms=round((time.monotonic()-start)*1000)
        passed=resp.ok and d.get('httpStatus')==200 and d.get('state')=='loaded' and d.get('url')==target and 'kirei' in d.get('title','').lower() and len(d.get('text',''))>500 and bool(d.get('jpeg')) and page.locator('.nb-live-frame').is_visible()
        verify('Kirei actual interactive viewport and readable catalog',passed,'actual external website',json.dumps({'ms':ms,'status':resp.status,'error':d.get('error'),'title':d.get('title'),'textLength':len(d.get('text','')),'rendering':d.get('rendering')}))
        if passed:
            original(page)
            page.wait_for_function("document.querySelector('.nb-live-frame')?.naturalWidth===960")
            page.screenshot(path=str(OUT/'08-kirei-original.png'))
            import base64
            (OUT/'08-kirei-publisher-viewport.jpg').write_bytes(base64.b64decode(d['jpeg']))
            verify('Kirei limits visibly disclosed',not (d.get('rendering',{}).get('domReady') is False or d.get('rendering',{}).get('blockedResources',0)>0) or bool(page.get_by_text('Some webpage resources were restricted or unavailable; layout or interactions may differ from Chrome.',exact=True).count() or page.get_by_text('Limited rendering: the live viewport is available, but some page resources did not finish loading.',exact=True).count()))
            before=d['jpeg']
            with page.expect_response(lambda r:r.url==ORIGIN+'/api/browser/interactive',timeout=30000) as sc:
                page.get_by_role('button',name='↓ Scroll').click()
            sr=sc.value;sd=sr.json();settle(page)
            verify('Kirei actual viewport scroll works',sr.ok and sd.get('state')=='loaded' and sd.get('jpeg')!=before,'actual external website',str(sr.status))
            page.screenshot(path=str(OUT/'09-kirei-scroll.png'))
        else:
            page.screenshot(path=str(OUT/'kirei-failure.png'))
    except Exception as exc:
        record('Kirei live compatibility journey',False,'actual external website',type(exc).__name__+': '+str(exc))
    finally:
        if ctx:end(ctx)
        save()
    browser.close()
save()
print('ACCEPTANCE_TOTAL '+json.dumps({'passed':sum(r['status']=='PASS' for r in records),'failed':sum(r['status']=='FAIL' for r in records),'total':len(records)}),flush=True)
if any(r['status']=='FAIL' for r in records):raise SystemExit(1)
