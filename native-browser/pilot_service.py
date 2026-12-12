"""Same-origin, authenticated read-only browser pilot. Not an arbitrary URL proxy."""
import asyncio
import base64
import hmac
import os
import time
from pathlib import Path
from aiohttp import web
from playwright.async_api import async_playwright
from browser_host import BrowserHost

ALLOWED = frozenset(('https://example.org/', 'https://example.com/'))
MAX_BODY = 2_000_000

async def capture(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(chromium_sandbox=True)
        try:
            context = await browser.new_context(java_script_enabled=False, service_workers='block',
                accept_downloads=False, ignore_https_errors=False, viewport={'width': 1000, 'height': 720})
            async def guarded(route):
                request = route.request
                if request.url != url or request.method != 'GET' or not request.is_navigation_request() or request.resource_type != 'document':
                    await route.abort(); return
                try:
                    response = await route.fetch(max_redirects=0, max_retries=0, timeout=10000)
                    content_type = response.headers.get('content-type', '')
                    if response.status != 200 or 'text/html' not in content_type.lower():
                        await route.abort(); return
                    body = await response.body()
                    if len(body) > MAX_BODY:
                        await route.abort(); return
                    await route.fulfill(status=200, body=body, headers={'content-type':content_type,
                        'content-security-policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"})
                except Exception:
                    await route.abort()
            await context.route('**/*', guarded)
            host = BrowserHost(context)
            tab = (await host.new_tab())['tab']
            result = await host.execute({'op':'navigate','tab':tab,'url':url})
            if result.get('state') != 'loaded' or result.get('url') != url:
                raise RuntimeError('navigation_failed')
            shot = await host.tabs[tab].screenshot(type='png', timeout=8000)
            if len(shot) > MAX_BODY:
                raise RuntimeError('screenshot_limit')
            return {**result, 'png':base64.b64encode(shot).decode('ascii'), 'scope':'live HTML document capture; scripts and subresources disabled; not independently verified'}
        finally:
            await browser.close()


def make_app(key, origin, static_root, capture_fn=capture):
    if len(key) < 32 or not origin.startswith('https://'):
        raise ValueError('pilot requires strong key and HTTPS origin')
    app = web.Application(client_max_size=4096)
    lock = asyncio.Lock()
    last = [0.0]
    async def health(request):
        return web.json_response({'mode':'read-only-pilot','allowed':sorted(ALLOWED)},headers={'Cache-Control':'no-store'})
    async def render(request):
        def fail(status, error):
            return web.json_response({'error':error},status=status,headers={'Cache-Control':'no-store'})
        if request.headers.get('Origin') != origin:
            return fail(403,'origin_denied')
        if not hmac.compare_digest(request.headers.get('Authorization','').encode(), ('Bearer '+key).encode()):
            return fail(401,'authorization_required')
        try:
            data = await request.json()
        except Exception:
            return fail(400,'invalid_json')
        if not isinstance(data,dict) or set(data) != {'url'} or not isinstance(data['url'],str) or data['url'] not in ALLOWED:
            return fail(400,'address_not_allowed')
        if lock.locked() or time.monotonic()-last[0] < 10:
            return fail(429,'pilot_rate_limit')
        async with lock:
            last[0] = time.monotonic()
            try:
                result = await asyncio.wait_for(capture_fn(data['url']), timeout=30)
                return web.json_response(result,headers={'Cache-Control':'no-store'})
            except Exception:
                return fail(502,'browser_capture_failed')
    app.router.add_get('/api/browser/health',health)
    app.router.add_post('/api/browser/capture',render)
    app.router.add_get('/health',lambda request:web.json_response({'status':'ready'}))
    async def index(request):
        return web.FileResponse(Path(static_root)/'index.html')
    app.router.add_get('/',index)
    app.router.add_static('/',static_root,show_index=False,follow_symlinks=False)
    return app

if __name__ == '__main__':
    web.run_app(make_app(os.environ['SEREN_BROWSER_KEY'],os.environ['RENDER_EXTERNAL_URL'].rstrip('/'),'/srv/app'),host='0.0.0.0',port=int(os.environ.get('PORT','10000')),access_log=None)
