"""Authenticated public-document browser. Original interactive lens opens locally."""
import asyncio
import base64
import hmac
import os
import time
from pathlib import Path
from email.message import Message
from urllib.parse import urljoin
from aiohttp import web
from playwright.async_api import async_playwright
from browser_host import BrowserHost, read_dom
from public_document import public_url, fetch_document, MAX_BODY


async def render_document(document, requested, *, launcher=None):
    url = public_url(document['url'])
    if len(document['body']) > MAX_BODY or document['httpStatus'] != 200:
        raise ValueError('invalid_document')
    async with async_playwright() as p:
        browser = await (launcher(p) if launcher else p.chromium.launch(chromium_sandbox=True, proxy={'server':'http://127.0.0.1:9'}, args=['--proxy-bypass-list=<-loopback>','--host-resolver-rules=MAP * ~NOTFOUND','--disable-background-networking']))
        try:
            context = await browser.new_context(java_script_enabled=False, service_workers='block',
                accept_downloads=False, ignore_https_errors=False, viewport={'width':1000,'height':720})
            # Fetched bytes are rendered on about:blank, not navigated as a remote origin.
            # Browser-level networking is disabled; the pinned HTTP client is the only fetcher.
            await context.route('**/*', lambda route: route.abort())
            await context.set_offline(True)
            await context.route_web_socket('**/*', lambda ws: ws.close())
            host = BrowserHost(context)
            tab = (await host.new_tab())['tab']
            page = host.tabs[tab]
            mime = Message(); mime['Content-Type'] = document['mime']
            try:
                html = document['body'].decode(mime.get_content_charset() or 'utf-8', errors='replace')
            except (LookupError, UnicodeError):
                html = document['body'].decode('utf-8', errors='replace')
            policy = "default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; form-action 'none'; base-uri 'none'"
            await page.set_content('<meta http-equiv="Content-Security-Policy" content="'+policy+'">'+html,
                wait_until='domcontentloaded',timeout=10000)
            result = await read_dom(page)
            if result['url']!='about:blank' or page.url!='about:blank':
                raise RuntimeError('unexpected_renderer_navigation')
            result.update({'tab':tab,'state':'loaded','url':url,'httpStatus':document['httpStatus']})
            raw_links = await page.locator('a[href]').evaluate_all('(els)=>els.slice(0,200).map(e=>({url:e.getAttribute("href"),title:(e.innerText||"").trim().slice(0,200)}))')
            links=[]; seen=set()
            for link in raw_links:
                try:
                    href=public_url(urljoin(url,link['url']))
                except (ValueError,TypeError):
                    continue
                if href in seen or not link['title']:
                    continue
                seen.add(href); links.append({'url':href,'title':link['title']})
                if len(links)>=60:
                    break
            shot = await page.screenshot(type='png', timeout=8000)
            if page.url!='about:blank' or len(shot)>MAX_BODY:
                raise RuntimeError('screenshot_limit')
            return {**result,'requestedUrl':requested,'png':base64.b64encode(shot).decode('ascii'),'links':links,
                    'scope':'live public HTML; isolated rendered preview; scripts and external subresources disabled; not independently verified'}
        finally:
            await browser.close()


async def capture(url):
    started=time.monotonic()
    document=await fetch_document(url)
    result=await render_document(document,url)
    result['elapsedMs']=round((time.monotonic()-started)*1000,2)
    return result


def make_app(key, origin, static_root, capture_fn=capture):
    if len(key)<32 or not origin.startswith('https://'):
        raise ValueError('pilot requires strong key and HTTPS origin')
    app=web.Application(client_max_size=4096)
    lock=asyncio.Lock(); last=[0.0]
    async def health(request):
        return web.json_response({'mode':'public-document','original':'local-browser-tab','scripts':False,'subresources':False},headers={'Cache-Control':'no-store'})
    async def render(request):
        def fail(status,error):
            return web.json_response({'error':error},status=status,headers={'Cache-Control':'no-store'})
        if request.headers.get('Origin')!=origin:
            return fail(403,'origin_denied')
        if not hmac.compare_digest(request.headers.get('Authorization','').encode(),('Bearer '+key).encode()):
            return fail(401,'authorization_required')
        try:
            data=await request.json()
            if not isinstance(data,dict) or set(data)!={'url'}:
                raise ValueError('invalid_request')
            url=public_url(data['url'])
        except (ValueError,TypeError,KeyError):
            return fail(400,'public_https_address_required')
        if lock.locked() or time.monotonic()-last[0]<2:
            return fail(429,'browser_busy_or_rate_limited')
        async with lock:
            last[0]=time.monotonic()
            try:
                result=await asyncio.wait_for(capture_fn(url),timeout=35)
                return web.json_response(result,headers={'Cache-Control':'no-store'})
            except asyncio.TimeoutError:
                print('capture_failed: timeout',flush=True)
                return fail(504,'browser_capture_timeout')
            except Exception as exc:
                print('capture_failed: '+type(exc).__name__,flush=True)
                return fail(502,'public_document_unavailable')
    app.router.add_get('/api/browser/health',health)
    app.router.add_post('/api/browser/capture',render)
    app.router.add_get('/health',lambda request:web.json_response({'status':'ready'}))
    async def index(request):
        return web.FileResponse(Path(static_root)/'index.html')
    app.router.add_get('/',index)
    app.router.add_static('/',static_root,show_index=False,follow_symlinks=False)
    return app

if __name__=='__main__':
    web.run_app(make_app(os.environ['SEREN_BROWSER_KEY'],os.environ['RENDER_EXTERNAL_URL'].rstrip('/'),'/srv/app'),host='0.0.0.0',port=int(os.environ.get('PORT','10000')),access_log=None)
