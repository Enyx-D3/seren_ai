"""Bounded, ephemeral interactive browser, with guarded GET-only upstream traffic."""
import asyncio
import base64
import secrets
import time
from urllib.parse import urlsplit
import aiohttp
from aiohttp import web
from playwright.async_api import async_playwright
from public_document import public_url, resolve_public, PinnedResolver

COOKIE = '__Host-seren-browser'
MAX_TABS = 2
IDLE = 180
LIFE = 600
RESOURCE_TYPES = frozenset(('document','stylesheet','script','image','font','xhr','fetch'))

async def guarded_get(url, kind):
    url = public_url(url)
    host = urlsplit(url).hostname
    ips = await resolve_public(host)
    connector = aiohttp.TCPConnector(resolver=PinnedResolver(host,ips),family=2,use_dns_cache=False,force_close=True,limit=1)
    async with aiohttp.ClientSession(connector=connector,trust_env=False,cookie_jar=aiohttp.DummyCookieJar(),auto_decompress=False,
            timeout=aiohttp.ClientTimeout(total=8,connect=4,sock_read=4)) as client:
        async with client.get(url,allow_redirects=False,headers={'Accept-Encoding':'identity','User-Agent':'Seren7-PublicBrowser/1.0'}) as r:
            headers = {k.lower():v for k,v in r.headers.items() if k.lower() in ('content-type','content-security-policy','x-content-type-options','location','cross-origin-resource-policy','access-control-allow-origin','cache-control')}
            if r.status in (301,302,303,307,308):
                # A redirect is only allowed after validation; Chromium still has no direct egress.
                from urllib.parse import urljoin
                headers['location'] = public_url(urljoin(url,headers.get('location','')))
                return r.status,headers,b''
            if r.status!=200 or r.headers.get('Content-Encoding','identity').lower()!='identity':
                raise ValueError('unsupported_response')
            mime=r.content_type
            if kind=='document' and mime not in ('text/html','application/xhtml+xml'):
                raise ValueError('html_only')
            if kind=='image' and mime not in ('image/png','image/jpeg','image/webp','image/gif','image/avif','image/x-icon'):
                raise ValueError('image_type')
            if kind=='stylesheet' and mime!='text/css':
                raise ValueError('stylesheet_type')
            if kind=='script' and mime not in ('application/javascript','text/javascript','application/x-javascript','application/ecmascript','text/ecmascript'):
                raise ValueError('script_type')
            limit=2_000_000 if kind=='document' else 500_000
            if r.content_length is not None and r.content_length>limit:raise ValueError('response_limit')
            body=bytearray()
            async for chunk in r.content.iter_chunked(32768):
                if len(body)+len(chunk)>limit:raise ValueError('response_limit')
                body.extend(chunk)
            headers.pop('location',None)
            return r.status,headers,bytes(body)

class Session:
    def __init__(self,fetcher,launcher=None):
        self.fetcher=fetcher; self.launcher=launcher; self.pages={}; self.top={}; self.status={}
        self.born=self.last=time.monotonic(); self.requests=0; self.bytes=0; self.actions=0; self.navs=0
        self.browser=self.context=self.pw=None; self.lock=asyncio.Lock(); self.opening=False
        self.active=False; self.deadline=0; self.op_requests=0; self.op_bytes=0
    async def start(self):
        self.pw=await async_playwright().start()
        try:
            self.browser=await (self.launcher(self.pw) if self.launcher else self.pw.chromium.launch(chromium_sandbox=True,
                proxy={'server':'http://127.0.0.1:9'},args=['--proxy-bypass-list=<-loopback>','--host-resolver-rules=MAP * ~NOTFOUND','--disable-background-networking','--disable-quic','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']))
            self.context=await self.browser.new_context(viewport={'width':960,'height':640},accept_downloads=False,service_workers='block',ignore_https_errors=False,permissions=[])
            await self.context.route('**/*',self.route)
            await self.context.route_web_socket('**/*',lambda ws:ws.close())
            self.context.on('page',lambda page:asyncio.create_task(self.reject_popup(page)))
        except BaseException:
            await self.close();raise
    async def reject_popup(self,page):
        if not self.opening and page not in self.pages.values():await page.close()
    async def route(self,route):
        r=route.request
        try:
            if not self.active or time.monotonic()>self.deadline or r.method!='GET' or r.resource_type not in RESOURCE_TYPES:
                raise ValueError('request_denied')
            url=public_url(r.url);page=r.frame.page
            if page not in self.pages.values():raise ValueError('unmanaged_page')
            if r.resource_type=='document':
                if r.frame!=page.main_frame:raise ValueError('frame_denied')
                self.top[page]=urlsplit(url).hostname
            elif r.resource_type in ('script','xhr','fetch') and urlsplit(url).hostname!=self.top.get(page):
                raise ValueError('cross_site_active_content')
            if self.requests>=120 or self.op_requests>=30 or self.bytes>=16_000_000 or self.op_bytes>=4_000_000:raise ValueError('traffic_budget')
            self.requests+=1;self.op_requests+=1
            status,headers,body=await self.fetcher(url,r.resource_type)
            if self.bytes+len(body)>16_000_000 or self.op_bytes+len(body)>4_000_000:raise ValueError('traffic_budget')
            self.bytes+=len(body);self.op_bytes+=len(body)
            if status in (301,302,303,307,308):
                # Playwright may skip interception on redirect hops. Fail closed rather than bypass the pinned resolver.
                raise ValueError('redirect_unsupported')
            if r.resource_type=='document':self.status[page]=status
            await route.fulfill(status=status,headers=headers,body=body)
        except Exception:
            try:await route.abort()
            except Exception:pass
    async def close(self):
        if self.browser:
            try:await self.browser.close()
            except Exception:pass
        if self.pw:
            try:await self.pw.stop()
            except Exception:pass
        self.pages.clear()
    def expired(self):
        now=time.monotonic();return now-self.last>IDLE or now-self.born>LIFE
    async def execute(self,cmd):
        if self.actions>=90 or self.requests>=120:raise ValueError('session_budget_exhausted')
        self.actions+=1;self.last=time.monotonic();self.active=True;self.deadline=self.last+15;self.op_requests=self.op_bytes=0
        try:
            tab=cmd['tab'];op=cmd['op'];page=self.pages.get(tab)
            if op=='close':
                if page:await page.close();self.pages.pop(tab,None);self.top.pop(page,None);self.status.pop(page,None)
                return {'state':'closed','tab':tab}
            if not page:
                if op!='navigate' or len(self.pages)>=MAX_TABS:raise ValueError('tab_unavailable')
                self.opening=True
                try:page=await self.context.new_page();self.pages[tab]=page
                finally:self.opening=False
            if op in ('navigate','back','forward','reload'):
                if self.navs>=20:raise ValueError('navigation_budget')
                self.navs+=1
                if op=='navigate':await page.goto(cmd['url'],wait_until='domcontentloaded',timeout=12000)
                elif op=='back':await page.go_back(wait_until='domcontentloaded',timeout=12000)
                elif op=='forward':await page.go_forward(wait_until='domcontentloaded',timeout=12000)
                else:await page.reload(wait_until='domcontentloaded',timeout=12000)
            elif op=='click':await page.mouse.click(cmd['x'],cmd['y'])
            elif op=='scroll':await page.mouse.move(cmd['x'],cmd['y']);await page.mouse.wheel(0,cmd['dy'])
            elif op=='key':await page.keyboard.press(cmd['key'])
            elif op=='text':
                allowed=await page.evaluate("""()=>{const e=document.activeElement;return !!e && (e.tagName==='TEXTAREA'||(e.tagName==='INPUT'&&['text','search','url','number'].includes(e.type))) && !/password|passcode|otp|token|secret|email|user(name)?|login/i.test((e.name||'')+' '+(e.id||'')+' '+(e.autocomplete||''))}""")
                if not allowed:raise ValueError('public_text_input_only')
                await page.keyboard.insert_text(cmd['text'])
            await page.wait_for_timeout(180)
            await page.wait_for_load_state('domcontentloaded',timeout=4000)
            url=public_url(page.url)
            text=(await page.locator('body').inner_text(timeout=2500))[:100000]
            image=await page.screenshot(type='jpeg',quality=65,timeout=4000)
            if len(image)>1_000_000:raise ValueError('frame_size')
            return {'state':'loaded','tab':tab,'url':url,'title':(await page.title())[:500],'text':text,'jpeg':base64.b64encode(image).decode('ascii'),'width':960,'height':640,'httpStatus':self.status.get(page),'scope':'Interactive public browser; GET only, no sign-in, downloads, uploads or cross-site scripts.'}
        finally:self.active=False


def command(data):
    if not isinstance(data,dict) or not isinstance(data.get('tab'),str) or data['tab'] not in ('1','2'):raise ValueError('tab')
    op=data.get('op'); fields={'navigate':{'url'},'click':{'x','y'},'scroll':{'x','y','dy'},'key':{'key'},'text':{'text'},'back':set(),'forward':set(),'reload':set(),'snapshot':set(),'close':set()}
    if not isinstance(op,str) or op not in fields or set(data)!=fields[op]|{'op','tab'}:raise ValueError('command')
    d=dict(data)
    if op=='navigate':d['url']=public_url(d['url'])
    if op in ('click','scroll'):
        if type(d['x']) is not int or type(d['y']) is not int or not 0<=d['x']<960 or not 0<=d['y']<640:raise ValueError('point')
    if op=='scroll' and (type(d['dy']) is not int or not -1200<=d['dy']<=1200):raise ValueError('scroll')
    if op=='key' and d['key'] not in ('Enter','Tab','Shift+Tab','Escape','Backspace','ArrowDown','ArrowUp','ArrowLeft','ArrowRight','PageDown','PageUp','Home','End','Delete'):raise ValueError('key')
    if op=='text' and (not isinstance(d['text'],str) or not 1<=len(d['text'])<=200 or any(ord(c)<32 for c in d['text'])):raise ValueError('text')
    return d


def install_interactive(app,origin,*,fetcher=guarded_get,launcher=None):
    session=None; token=None; gate=asyncio.Lock(); last_start=0.; last_action=0.
    def reply(data,status=200):return web.json_response(data,status=status,headers={'Cache-Control':'no-store'})
    def owns_session(request):
        value=request.cookies.get(COOKIE,'')
        return session is not None and isinstance(value,str) and value.isascii() and secrets.compare_digest(value,token)
    async def dispose():
        nonlocal session,token
        old=session;session=token=None
        if old:await old.close()
    async def lifecycle(app):
        async def reap():
            while True:
                await asyncio.sleep(10)
                if not gate.locked():
                    async with gate:
                        if session and session.expired():await dispose()
        task=asyncio.create_task(reap())
        yield
        task.cancel();await asyncio.gather(task,return_exceptions=True)
        await dispose()
    app.cleanup_ctx.append(lifecycle)
    async def run(request):
        nonlocal session,token,last_start,last_action
        if request.headers.get('Origin')!=origin:return reply({'error':'origin_denied'},403)
        try:cmd=command(await request.json())
        except (ValueError,TypeError,KeyError):return reply({'error':'invalid_command'},400)
        if gate.locked():return reply({'error':'browser_busy'},429)
        async with gate:
            if session and session.expired():await dispose()
            owns=owns_session(request)
            if session and not owns:return reply({'error':'free_browser_session_busy'},429)
            if not session:
                if cmd['op']!='navigate':return reply({'error':'session_expired'},410)
                if time.monotonic()-last_start<5:return reply({'error':'session_rate_limit'},429)
                last_start=time.monotonic();session=Session(fetcher,launcher);token=secrets.token_urlsafe(32)
                try:await asyncio.wait_for(session.start(),15)
                except BaseException:
                    await dispose()
                    if asyncio.current_task().cancelling():raise
                    return reply({'error':'renderer_unavailable'},503)
            if time.monotonic()-last_action<0.18:return reply({'error':'action_rate_limit'},429)
            last_action=time.monotonic()
            try:result=await asyncio.wait_for(session.execute(cmd),25);response=reply(result)
            except (Exception,asyncio.CancelledError) as exc:
                if isinstance(exc,asyncio.CancelledError):await dispose();raise
                print('interactive_error '+type(exc).__name__,flush=True)
                response=reply({'error':str(exc) if isinstance(exc,ValueError) else 'navigation_or_render_failed'},502)
            if session:
                response.set_cookie(COOKIE,token,secure=True,httponly=True,samesite='Strict',path='/',max_age=LIFE)
            return response
    async def end(request):
        if request.headers.get('Origin')!=origin:return reply({'error':'origin_denied'},403)
        if gate.locked():return reply({'error':'browser_busy'},429)
        async with gate:
            if owns_session(request):await dispose()
        response=reply({'state':'closed'});response.del_cookie(COOKIE,path='/',secure=True,httponly=True,samesite='Strict');return response
    app.router.add_post('/api/browser/interactive',run)
    app.router.add_post('/api/browser/end',end)
