"""Real sandboxed Chromium regression for a readable page with stalled defer script."""
import asyncio, base64, time
from interactive_browser import Session, safe_error, MAX_PASSIVE_REQUESTS, MAX_OP_REQUESTS, MAX_OP_BYTES

async def main():
    checks=[]
    def check(name,p):assert p,name;checks.append(name);print('PASS',name,flush=True)
    calls=[]
    async def fetch(url,kind):
        calls.append((url,kind))
        if url.endswith('/slow.js'):
            await asyncio.sleep(8)
            return 200,{'content-type':'application/javascript'},b'document.body.dataset.complete="yes"'
        if url.endswith('/bad'):raise ValueError('upstream_http_429')
        if url.endswith('/empty'):return 200,{'content-type':'text/html'},b'<html><head><script defer src="/slow.js"></script></head><body></body></html>'
        if url.endswith('/priority'):
            html='<title>Priority catalog</title>'+''.join('<link rel="preload" as="image" href="/image'+str(i)+'.png">' for i in range(45))+'<script src="/critical.js"></script><body><h1>Catalog content</h1><p id="state"></p></body>'
            return 200,{'content-type':'text/html'},html.encode()
        if url.endswith('/critical.js'):return 200,{'content-type':'application/javascript'},b'window.addEventListener("DOMContentLoaded",()=>document.querySelector("#state").textContent="essential script ran")'
        if kind=='image':return 200,{'content-type':'image/png'},b''
        if url.endswith('/simple'):return 200,{'content-type':'text/html'},b'<title>Simple</title><h1>Simple document</h1>'
        return 200,{'content-type':'text/html'},b'<html><head><title>Heavy page</title><script defer src="/slow.js"></script></head><body><h1>Actual visible catalog</h1><button onclick="this.textContent=\'clicked\'">Click me</button><script src="https://cross.example.net/no.js"></script></body></html>'
    s=Session(fetch);await s.start()
    try:
        start=time.monotonic()
        d=await s.execute({'op':'navigate','tab':'1','url':'https://example.org/heavy'})
        check('actual Chromium viewport with committed visible text',d['httpStatus']==200 and d['title']=='Heavy page' and 'Actual visible catalog' in d['text'] and base64.b64decode(d['jpeg']).startswith(b'\xff\xd8\xff'))
        check('bounded slow-resource wait truthfully labeled',d['rendering']['domReady'] is False and time.monotonic()-start<15)
        check('cross-site active content remains denied',not any('cross.example.net' in u for u,k in calls))
        check('original capture mechanism and bounded size',d['rendering']['capture']=='chromium_viewport' and len(base64.b64decode(d['jpeg']))<=1000000)
        try:await s.execute({'op':'navigate','tab':'1','url':'https://example.org/bad'})
        except ValueError as ex:check('upstream refusal not rendered as stale success',safe_error(ex)=='upstream_http_429')
        else:raise AssertionError('bad upstream rendered')
        d=await s.execute({'op':'navigate','tab':'1','url':'https://example.org/simple'})
        check('subsequent ordinary page recovers',d['title']=='Simple' and d['rendering']['domReady'] and 'Simple document' in d['text'])
        d=await s.execute({'op':'navigate','tab':'1','url':'https://example.org/priority'})
        check('optional image flood cannot starve essential parser script',d['title']=='Priority catalog' and 'essential script ran' in d['text'])
        check('passive request cap respected',sum(k=='image' for u,k in calls)<=MAX_PASSIVE_REQUESTS)
        check('request and reserved byte budget bounded',s.op_requests<=MAX_OP_REQUESTS and s.op_bytes+s.op_reserved<=MAX_OP_BYTES)
    finally:await s.close()
    print('COMPLEX_RENDER_TOTAL',len(checks))
asyncio.run(main())
