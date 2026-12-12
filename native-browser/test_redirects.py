"""Local independent redirect policy tests; real Chromium tests run separately."""
import asyncio
from interactive_browser import document_chain, safe_error, Session

async def main():
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name);print('PASS',name)
    async def run(routes,start='https://example.org/'):
        called=[]
        async def fetch(url,kind):
            called.append((url,kind));return routes[url]
        try:return await document_chain(start,fetch),called
        except Exception as exc:return safe_error(exc),called
    final=(200,{'content-type':'text/html'},b'<h1>Final</h1>')
    r,called=await run({'https://example.org/':(301,{'location':'https://example.com/a'},b''),'https://example.com/a':(302,{'location':'/b'},b''),'https://example.com/b':final})
    check('cross-host and relative redirects preserve final URL',r==('https://example.com/b',*final))
    check('all hops use guarded fetch',called==[('https://example.org/','document'),('https://example.com/a','document'),('https://example.com/b','document')])
    for loc in ['https://127.0.0.1/','http://example.com/','https://user:secret@example.com/','https://169.254.169.254/','https://host.internal/','https://[::1]/','https://example.com:8443/','file:///etc/passwd','https://example.com\\@127.0.0.1/']:
        r,c=await run({'https://example.org/':(302,{'location':loc},b'')})
        check('unsafe redirect '+repr(loc),r=='redirect_address_denied' and len(c)==1)
    r,c=await run({'https://example.org/':(302,{'location':'/'},b'')});check('loop rejected',r=='redirect_loop' and len(c)==1)
    r,c=await run({'https://example.org/':(302,{},b'')});check('missing location rejected',r=='redirect_missing_location')
    r,c=await run({f'https://example.org/{i}':(302,{'location':f'/{i+1}'},b'') for i in range(6)},'https://example.org/0');check('bounded hop count',r=='redirect_limit' and len(c)==5)
    async def denied(url,kind):raise ValueError('upstream_http_429')
    try:await document_chain('https://example.org/',denied)
    except ValueError as exc:check('upstream HTTP status preserved',safe_error(exc)=='upstream_http_429')
    check('unknown errors hide details',safe_error(ValueError('https://example.org/?private=1'))=='navigation_or_render_failed')
    check('invalid upstream status hidden',safe_error(ValueError('upstream_http_999'))=='navigation_or_render_failed')
    s=Session(denied)
    try:await s.budget_fetch('https://example.org/','document')
    except ValueError as exc:check('inactive session cannot fetch',str(exc)=='request_denied')
    print('TOTAL',len(checks))
asyncio.run(main())
