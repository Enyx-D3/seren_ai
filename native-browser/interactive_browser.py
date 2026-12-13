"""Bounded, ephemeral interactive browser, with guarded GET-only upstream traffic."""
import asyncio
import base64
import secrets
import time
from collections import Counter
from urllib.parse import urlsplit, urljoin
import aiohttp
from aiohttp import web
from playwright.async_api import async_playwright, Error as BrowserError, TimeoutError as BrowserTimeout
from public_document import public_url, resolve_public, PinnedResolver

COOKIE = '__Host-seren-browser'
MAX_TABS = 2
IDLE = 180
LIFE = 600
REDIRECTS = frozenset((301,302,303,307,308))
MAX_DOCUMENT_REDIRECTS = 4
DOM_WAIT_MS = 5500
FRAME_TIMEOUT = 4
MAX_OP_REQUESTS = 80
MAX_SESSION_REQUESTS = 240
MAX_OP_BYTES = 12_000_000
MAX_SESSION_BYTES = 32_000_000
MAX_PASSIVE_REQUESTS = 18
PASSIVE_TYPES = frozenset(('image','font','xhr','fetch'))


def resource_limit(kind):
    return 2_000_000 if kind=='document' else 1_000_000 if kind in ('script','stylesheet') else 500_000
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
            if r.status in REDIRECTS:
                return r.status,headers,b''
            if r.status!=200:
                raise ValueError('upstream_http_'+str(r.status))
            if r.headers.get('Content-Encoding','identity').lower()!='identity':
                raise ValueError('unsupported_encoding')
            mime=r.content_type
            if kind=='document' and mime not in ('text/html','application/xhtml+xml'):
                raise ValueError('html_only')
            if kind=='image' and mime not in ('image/png','image/jpeg','image/webp','image/gif','image/avif','image/x-icon'):
                raise ValueError('image_type')
            if kind=='stylesheet' and mime!='text/css':
                raise ValueError('stylesheet_type')
            if kind=='script' and mime not in ('application/javascript','text/javascript','application/x-javascript','application/ecmascript','text/ecmascript'):
                raise ValueError('script_type')
            limit=resource_limit(kind)
            if r.content_length is not None and r.content_length>limit:raise ValueError('response_limit')
            body=bytearray()
            async for chunk in r.content.iter_chunked(32768):
                if len(body)+len(chunk)>limit:raise ValueError('response_limit')
                body.extend(chunk)
            headers.pop('location',None)
            return r.status,headers,bytes(body)

# Only the pinned server fetcher follows a redirect. Chromium never receives a 3xx
# response or gains direct egress. Preserve the final document's real origin.
async def document_chain(raw, fetch):
    url=public_url(raw); seen=set()
    for hop in range(MAX_DOCUMENT_REDIRECTS+1):
        if url in seen:raise ValueError('redirect_loop')
        seen.add(url)
        status,headers,body=await fetch(url,'document')
        if status not in REDIRECTS:return url,status,headers,body
        if hop==MAX_DOCUMENT_REDIRECTS:raise ValueError('redirect_limit')
        location=headers.get('location')
        if not location:raise ValueError('redirect_missing_location')
        try:url=public_url(urljoin(url,location))
        except (ValueError,TypeError):raise ValueError('redirect_address_denied') from None
    raise ValueError('redirect_limit')


def safe_error(exc):
    # Only stable error codes, never URLs, query strings or remote content.
    if isinstance(exc,asyncio.TimeoutError):return 'navigation_timeout'
    if isinstance(exc,ValueError):
        code=str(exc)
        if code in {'redirect_loop','redirect_limit','redirect_missing_location','redirect_address_denied',
                    'redirect_unsupported','html_only','unsupported_encoding','response_limit','traffic_budget',
                    'session_budget_exhausted','navigation_budget','nonpublic_dns_answer','public_https_hostname_required',
                    'invalid_address','ip_literals_denied','dns_answer_limit','empty_dns_answer','tab_unavailable',
                    'public_text_input_only','frame_size','request_denied','frame_denied','unmanaged_page','cross_site_active_content',
                    'browser_commit_timeout','browser_dom_timeout','browser_text_timeout','browser_capture_timeout','browser_render_failed','passive_resource_budget'}:
            return code
        if code.startswith('upstream_http_') and code[14:].isdigit() and 100<=int(code[14:])<=599:return code
    if isinstance(exc,aiohttp.ClientConnectorCertificateError):return 'upstream_tls_failure'
    if isinstance(exc,aiohttp.ClientError):return 'upstream_connection_failure'
    if isinstance(exc,OSError):return 'upstream_connection_failure'
    return 'navigation_or_render_failed'

class Session:
    def __init__(self,fetcher,launcher=None):
        self.fetcher=fetcher; self.launcher=launcher; self.pages={}; self.top={}; self.status={}
        self.born=self.last=time.monotonic(); self.requests=0; self.bytes=0; self.actions=0; self.navs=0
        self.browser=self.context=self.pw=None; self.lock=asyncio.Lock(); self.opening=False
        self.active=False; self.deadline=0; self.op_requests=0; self.op_bytes=0
        self.preloaded={}; self.redirect_target={}; self.document_error={}
        self.stage='idle'; self.op_epoch=0; self.blocked_resources=0; self.partial={}; self.op_started=0.
        self.critical_lane=asyncio.Semaphore(6);self.passive_lane=asyncio.Semaphore(2)
        self.reserved_bytes=0;self.pending_fetches=set();self.op_reserved=0;self.op_passive=0;self.block_reasons=Counter()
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
    async def budget_fetch(self,url,kind):
        if not self.active or time.monotonic()>self.deadline:raise ValueError('request_denied')
        epoch=self.op_epoch
        passive=kind in PASSIVE_TYPES
        # Reserve admission before awaiting; optional requests cannot consume
        # all the slots needed by parser-blocking scripts/stylesheets.
        if self.requests>=MAX_SESSION_REQUESTS or self.op_requests>=MAX_OP_REQUESTS:raise ValueError('traffic_budget')
        if passive and self.op_passive>=MAX_PASSIVE_REQUESTS:raise ValueError('passive_resource_budget')
        self.requests+=1;self.op_requests+=1
        if passive:self.op_passive+=1
        lane=self.passive_lane if passive else self.critical_lane
        remaining=self.deadline-time.monotonic()
        if remaining<=0:raise ValueError('request_denied')
        await asyncio.wait_for(lane.acquire(),remaining)
        reserve=resource_limit(kind);reserved=False;charged=0;task=None
        try:
            if not self.active or epoch!=self.op_epoch or time.monotonic()>self.deadline:raise ValueError('request_denied')
            if self.bytes+self.reserved_bytes+reserve>MAX_SESSION_BYTES or self.op_bytes+self.op_reserved+reserve>MAX_OP_BYTES:raise ValueError('traffic_budget')
            self.reserved_bytes+=reserve;self.op_reserved+=reserve;reserved=True
            remaining=self.deadline-time.monotonic()
            # Failed/aborted transfers conservatively consume their maximum
            # possible body allowance; successful transfers charge actual bytes.
            charged=reserve
            task=asyncio.create_task(self.fetcher(url,kind));self.pending_fetches.add(task)
            status,headers,body=await asyncio.wait_for(task,remaining)
            if len(body)>reserve:raise ValueError('response_limit')
            charged=len(body)
            if not self.active or epoch!=self.op_epoch or time.monotonic()>self.deadline:raise ValueError('request_denied')
            return status,headers,body
        finally:
            if task:self.pending_fetches.discard(task)
            if reserved:
                self.reserved_bytes-=reserve;self.bytes+=charged
                if epoch==self.op_epoch:self.op_reserved-=reserve;self.op_bytes+=charged
            lane.release()
    async def route(self,route):
        r=route.request;page=None;main=False;epoch=self.op_epoch
        try:
            if not self.active or time.monotonic()>self.deadline or r.method!='GET' or r.resource_type not in RESOURCE_TYPES:
                raise ValueError('request_denied')
            page=r.frame.page
            if page not in self.pages.values():raise ValueError('unmanaged_page')
            main=r.resource_type=='document' and r.frame==page.main_frame
            url=public_url(r.url)
            if r.resource_type=='document':
                if not main:raise ValueError('frame_denied')
                staged=self.preloaded.pop(page,None)
                if staged and staged[0]==url:
                    final,status,headers,body=staged
                else:
                    final,status,headers,body=await document_chain(url,self.budget_fetch)
                if final!=url:
                    # Do not give Chromium a redirect it could follow outside interception.
                    self.preloaded[page]=(final,status,headers,body)
                    self.redirect_target[page]=final
                    await route.abort();return
                self.top[page]=urlsplit(url).hostname
                self.status[page]=status
            else:
                if r.resource_type in ('script','xhr','fetch') and urlsplit(url).hostname!=self.top.get(page):
                    raise ValueError('cross_site_active_content')
                status,headers,body=await self.budget_fetch(url,r.resource_type)
                if status in REDIRECTS:raise ValueError('redirect_unsupported')
            if not self.active or epoch!=self.op_epoch:raise ValueError('request_denied')
            await route.fulfill(status=status,headers=headers,body=body)
        except Exception as exc:
            if epoch==self.op_epoch and self.active:
                if main and page is not None:self.document_error[page]=safe_error(exc)
                else:
                    self.blocked_resources+=1;self.block_reasons[safe_error(exc)]+=1
            try:await route.abort()
            except Exception:pass
    async def settle_navigation(self,page):
        self.stage='dom_ready'
        # Link/back/reload may initiate a redirect while Chromium processes an input.
        # Re-enter through a fresh guarded navigation to the validated final origin.
        for _ in range(MAX_DOCUMENT_REDIRECTS+1):
            await page.wait_for_timeout(180)
            target=self.redirect_target.pop(page,None)
            if target:
                try:
                    self.stage='commit'
                    await page.goto(target,wait_until='commit',timeout=12000)
                    self.stage='dom_ready'
                except BrowserError:
                    if page in self.document_error:raise ValueError(self.document_error.pop(page)) from None
                    if page not in self.redirect_target:raise
                continue
            if page in self.document_error:raise ValueError(self.document_error.pop(page))
            try:
                await page.wait_for_load_state('domcontentloaded',timeout=DOM_WAIT_MS)
                self.partial[page]=False
            except BrowserTimeout:
                # A deferred script or stylesheet must not make an already
                # committed, readable document unusable. Mark it explicitly.
                if page in self.redirect_target or page in self.document_error:continue
                if self.status.get(page)!=200:raise ValueError('browser_dom_timeout')
                try:await page.locator('body').wait_for(state='attached',timeout=1000)
                except BrowserTimeout:raise ValueError('browser_dom_timeout') from None
                self.partial[page]=True
            if page in self.redirect_target or page in self.document_error:continue
            return
        raise ValueError('redirect_limit')
    async def viewport(self,page):
        # Chromium's own compositor capture avoids Playwright waiting for
        # document.fonts.ready. This is the live viewport, not an HTML surrogate.
        self.stage='capture'
        cdp=None
        try:
            cdp=await asyncio.wait_for(self.context.new_cdp_session(page),1.5)
            data=await asyncio.wait_for(cdp.send('Page.captureScreenshot',{
                'format':'jpeg','quality':65,'fromSurface':True,'captureBeyondViewport':False}),FRAME_TIMEOUT)
            image=base64.b64decode(data['data'],validate=True)
        except (asyncio.TimeoutError,BrowserTimeout):
            raise ValueError('browser_capture_timeout') from None
        finally:
            if cdp:
                try:await asyncio.wait_for(cdp.detach(),0.5)
                except Exception:pass
        if len(image)>1_000_000 or not image.startswith(b'\xff\xd8\xff'):raise ValueError('frame_size')
        return image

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
        if self.actions>=90 or self.requests>=MAX_SESSION_REQUESTS:raise ValueError('session_budget_exhausted')
        self.actions+=1;self.last=time.monotonic();self.active=True;self.deadline=self.last+15;self.op_requests=self.op_bytes=0
        self.op_epoch+=1;self.blocked_resources=0;self.op_started=self.last;self.stage='command'
        self.op_reserved=0;self.op_passive=0;self.block_reasons.clear()
        try:
            tab=cmd['tab'];op=cmd['op'];page=self.pages.get(tab)
            if op=='close':
                if page:await page.close();self.pages.pop(tab,None);self.top.pop(page,None);self.status.pop(page,None);self.preloaded.pop(page,None);self.redirect_target.pop(page,None);self.document_error.pop(page,None);self.partial.pop(page,None)
                return {'state':'closed','tab':tab}
            if not page:
                if op!='navigate' or len(self.pages)>=MAX_TABS:raise ValueError('tab_unavailable')
                self.opening=True
                try:page=await self.context.new_page();self.pages[tab]=page
                finally:self.opening=False
            self.preloaded.pop(page,None);self.redirect_target.pop(page,None);self.document_error.pop(page,None)
            if op in ('navigate','back','forward','reload'):
                if self.navs>=20:raise ValueError('navigation_budget')
                self.navs+=1
                try:
                    if op=='navigate':
                        self.stage='document_fetch'
                        staged=await document_chain(cmd['url'],self.budget_fetch)
                        self.preloaded[page]=staged
                        self.stage='commit'
                        await page.goto(staged[0],wait_until='commit',timeout=12000)
                    elif op=='back':
                        self.stage='commit';await page.go_back(wait_until='commit',timeout=12000)
                    elif op=='forward':
                        self.stage='commit';await page.go_forward(wait_until='commit',timeout=12000)
                    else:
                        self.stage='commit';await page.reload(wait_until='commit',timeout=12000)
                except BrowserError:
                    if page in self.document_error:raise ValueError(self.document_error.pop(page)) from None
                    if page not in self.redirect_target:raise
            elif op=='click':await page.mouse.click(cmd['x'],cmd['y'])
            elif op=='scroll':await page.mouse.move(cmd['x'],cmd['y']);await page.mouse.wheel(0,cmd['dy'])
            elif op=='key':await page.keyboard.press(cmd['key'])
            elif op=='text':
                allowed=await page.evaluate("""()=>{const e=document.activeElement;return !!e && (e.tagName==='TEXTAREA'||(e.tagName==='INPUT'&&['text','search','url','number'].includes(e.type))) && !/password|passcode|otp|token|secret|email|user(name)?|login/i.test((e.name||'')+' '+(e.id||'')+' '+(e.autocomplete||''))}""")
                if not allowed:raise ValueError('public_text_input_only')
                await page.keyboard.insert_text(cmd['text'])
            await self.settle_navigation(page)
            self.stage='text'
            url=public_url(page.url)
            text=(await asyncio.wait_for(page.locator('body').inner_text(timeout=2500),3))[:100000]
            if self.partial.get(page) and not text.strip():raise ValueError('browser_dom_timeout')
            title=(await asyncio.wait_for(page.title(),1.5))[:500]
            image=await self.viewport(page)
            # Never return evidence from one URL with a frame from a subsequent navigation.
            if page in self.document_error:raise ValueError(self.document_error.pop(page))
            if page in self.redirect_target or public_url(page.url)!=url:raise ValueError('browser_render_failed')
            readiness={'domReady':not self.partial.get(page,False),'blockedResources':self.blocked_resources,
                       'resourceRequests':self.op_requests,'capture':'chromium_viewport','blockReasons':dict(self.block_reasons),
                       'elapsedMs':round((time.monotonic()-self.op_started)*1000)}
            print('interactive_render '+str(readiness),flush=True)
            return {'state':'loaded','tab':tab,'url':url,'title':title,'text':text,'jpeg':base64.b64encode(image).decode('ascii'),'width':960,'height':640,'httpStatus':self.status.get(page),'rendering':readiness,'scope':'Interactive public browser; GET only, no sign-in, downloads, uploads or cross-site scripts.'}
        except (BrowserTimeout,asyncio.TimeoutError):
            code={'commit':'browser_commit_timeout','dom_ready':'browser_dom_timeout','text':'browser_text_timeout','capture':'browser_capture_timeout'}.get(self.stage,'navigation_timeout')
            raise ValueError(code) from None
        except BrowserError:
            raise ValueError('browser_render_failed') from None
        finally:
            self.active=False
            pending=list(self.pending_fetches)
            for task in pending:task.cancel()
            if pending:await asyncio.gather(*pending,return_exceptions=True)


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
                code=safe_error(exc)
                print('interactive_error '+code+' stage='+session.stage+' requests='+str(session.op_requests)+' blocked='+str(session.blocked_resources)+' reasons='+str(dict(session.block_reasons)),flush=True)
                response=reply({'error':code},502)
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
