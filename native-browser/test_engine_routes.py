import asyncio
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
from fetch_engine import read_page, install_fetch, fetch_error, DocumentText
from search_engine import install_search, normalize

ORIGIN='https://seren.example.org'
HTML=b'''<html><head><title>Evidence &amp; facts</title><style>bad CSS</style></head><body><h1>Primary evidence</h1><p>One &amp; two.</p><script>bad script</script><template><p>bad template</p></template><noscript>bad noscript</noscript><svg>bad SVG</svg><a href="/second">Second source</a><a href="https://127.0.0.1/">Private</a><a href="javascript:alert(1)">Script link</a><a href="/second">Duplicate</a></body></html>'''
async def main():
    checks=[];fetched=[];searched=[]
    def check(name,test):assert test,name;checks.append(name);print('PASS',name)
    async def fetch(url):
        fetched.append(url)
        if url.endswith('/denied'):raise ValueError('upstream_http_429')
        return {'url':'https://example.org/article','body':HTML,'mime':'text/html; charset=utf-8','httpStatus':200}
    async def reader(url):return await read_page(url,fetcher=fetch)
    r=await reader('https://example.org/start')
    check('read uses fetch only',fetched==['https://example.org/start'] and r['engine']=='fetch' and 'jpeg' not in r)
    check('actual final origin and requested address preserved',r['url']=='https://example.org/article' and r['requestedUrl']=='https://example.org/start')
    check('title and entity decoded',r['title']=='Evidence & facts' and 'One & two.' in r['text'])
    check('script, style, template, svg and noscript excluded','bad ' not in r['text'])
    check('source link validated and deduplicated',r['links']==[{'url':'https://example.org/second','title':'Second source'}])
    p=DocumentText('https://example.org/');p.feed('<p>'+'a'*150000+'</p>');check('text cap',len(p.result()[1])<=100000)
    check('upstream 429 preserved',fetch_error(ValueError('upstream_http_429'))=='upstream_http_429')
    check('private exception details hidden',fetch_error(ValueError('sensitive URL'))=='fetch_unavailable')
    app=web.Application(client_max_size=4096);install_fetch(app,ORIGIN,reader=reader);install_search(app,ORIGIN)
    async with TestClient(TestServer(app)) as c:
        async def post(url,origin=ORIGIN,**extra):return await c.post('/api/browser/fetch',json={'url':url,**extra},headers={'Origin':origin})
        n=len(fetched);r=await post('https://example.org/','https://other.example');check('cross-origin fetch denied',r.status==403 and len(fetched)==n)
        for u in ('https://127.0.0.1/','http://example.org/','https://user:secret@example.org/','file:///etc/passwd','https://service.internal/'):
            r=await post(u);check('unsafe URL rejected '+u.split(':')[0],r.status==400 and len(fetched)==n)
        r=await post('https://example.org/',x=1);check('unknown fetch field rejected',r.status==400)
        r=await post('https://example.org/');d=await r.json();check('keyless fetch endpoint works',r.status==200 and d['engine']=='fetch' and 'Set-Cookie' not in r.headers and r.headers['Cache-Control']=='no-store')
        r=await post('https://example.org/');check('fetch rate limit',r.status==429)
        await asyncio.sleep(.51);r=await post('https://example.org/denied');check('upstream refusal not fake success',r.status==502 and (await r.json())['error']=='upstream_http_429')
        r=await c.get('/api/research?q=test');check('unconfigured general search explicit 503 not 404',r.status==503 and (await r.json())['error']=='general_search_not_configured')
        r=await c.get('/api/research?q=one&q=two');check('ambiguous query rejected',r.status==400)
        r=await c.get('/api/research?q=test',headers={'Origin':'https://other.example'});check('cross-origin search rejected',r.status==403)
    items={'web':{'results':[{'title':'<b>Title</b>','description':'A <em>source</em>','url':'https://example.org/'},{'title':'Duplicate','description':'Text','url':'https://example.org/'},{'title':'Private','description':'Text','url':'https://127.0.0.1/'},None]}}
    check('search provider normalization',normalize(items)==[{'title':'Title','excerpt':'A source','url':'https://example.org/'}])
    async def provider(q,key):searched.append(q);return normalize(items)
    app=web.Application();install_search(app,ORIGIN,key='test-only-key',provider=provider)
    async with TestClient(TestServer(app)) as c:
        r=await c.get('/api/research?q=source');d=await r.json();check('separate configured search contract',r.status==200 and d['provider']=='Brave Search' and len(d['results'])==1 and searched==['source'])
        check('key not exposed','test-only-key' not in str(d))
        r=await c.get('/api/research?q=again');check('search rate limit',r.status==429 and searched==['source'])
    exacalls=[]
    async def exa(q,key):exacalls.append((q,key));return normalize(items)
    app=web.Application();install_search(app,ORIGIN,key='legacy-key',provider=provider,exa_key='exa-fixture',exa_provider=exa,exa_limit=1)
    async with TestClient(TestServer(app)) as c:
        r=await c.get('/api/research?q=exa');d=await r.json();check('Exa is primary, correct attribution',r.status==200 and d['provider']=='Exa Search' and d['cached'] is False and exacalls==[('exa','exa-fixture')])
        check('Exa secret never in response','exa-fixture' not in str(d))
        r=await c.get('/api/research?q=exa');d=await r.json();check('bounded cache avoids duplicate Exa call',r.status==200 and d['cached'] is True and len(exacalls)==1)
        r=await c.get('/api/research?q=other');check('pilot cap denies new provider call',r.status==429 and (await r.json())['error']=='exa_pilot_limit' and len(exacalls)==1)
    errors=[]
    async def exa_denied(q,key):errors.append(q);raise ValueError('exa_http_402')
    app=web.Application();install_search(app,ORIGIN,key='legacy-key',provider=provider,exa_key='exa-fixture',exa_provider=exa_denied)
    async with TestClient(TestServer(app)) as c:
        r=await c.get('/api/research?q=denied');check('Exa failure does not fall through to paid legacy adapter',r.status==502 and searched==['source'] and errors==['denied'])
        r=await c.get('/api/research?q=again');check('billing refusal blocks further requests',r.status==429 and errors==['denied'])
    print('ENGINE_TOTAL',len(checks))
asyncio.run(main())
