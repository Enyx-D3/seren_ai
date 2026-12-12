"""Real Chromium, controlled upstream fixture; no live-network claim."""
import asyncio
import os
from aiohttp import web
from aiohttp.test_utils import TestServer,TestClient
from interactive_browser import install_interactive,COOKIE,command

HTML=b'''<!doctype html><title>Seren test</title><link rel="stylesheet" href="/style.css"><h1>Original interactive page</h1><button id="toggle" onclick="this.textContent='Changed by real click'">Click me</button><input id="search" type="search" oninput="document.querySelector('#result').textContent=this.value"><p id="result"></p><a href="/second">Second page</a><img src="https://127.0.0.1/blocked.png"><script src="https://cross.example.net/no.js"></script><div style="height:1200px">Scroll space</div><button>Bottom button</button>'''
async def main():
    calls=[];checks=[]
    def check(name,p):assert p,name;checks.append(name);print('PASS',name,flush=True)
    async def fetch(url,kind):
        calls.append((url,kind))
        if url.endswith('/redirect'):
            return 302,{'location':'https://example.com/redirect2'},b''
        if url.endswith('/redirect2'):
            return 301,{'location':'/second'},b''
        if url.endswith('/unsafe-redirect'):
            return 302,{'location':'https://127.0.0.1/'},b''
        if url.endswith('/style.css'):return 200,{'content-type':'text/css'},b'body {font-family:sans-serif} button {padding:10px}'
        if url.endswith('/second'):return 200,{'content-type':'text/html'},b'<title>Second</title><h1>Second document</h1>'
        return 200,{'content-type':'text/html'},HTML
    origin='https://seren.example.org';app=web.Application(client_max_size=4096)
    async def launcher(p):return await p.chromium.launch(executable_path=os.getenv('SEREN_CHROMIUM') or None,chromium_sandbox=os.getenv('SEREN_TEST_SANDBOX')=='1',proxy={'server':'http://127.0.0.1:9'},args=['--proxy-bypass-list=<-loopback>','--host-resolver-rules=MAP * ~NOTFOUND'])
    install_interactive(app,origin,fetcher=fetch,launcher=launcher)
    async with TestClient(TestServer(app)) as c:
        headers={'Origin':origin};cookie={}
        async def send(op,tab='1',status=200,**fields):
            await asyncio.sleep(.19)
            r=await c.post('/api/browser/interactive',json={'op':op,'tab':tab,**fields},headers=headers,cookies=cookie)
            data=await r.json();assert r.status==status,(op,r.status,data)
            if COOKIE in r.cookies:cookie[COOKIE]=r.cookies[COOKIE].value
            return data,r
        r=await c.post('/api/browser/interactive',json={'op':'navigate','tab':'1','url':'https://example.org/'})
        check('origin rejected',r.status==403)
        await send('navigate',status=400,url='https://127.0.0.1/')
        check('private address rejected before launch',not calls)
        d,r=await send('navigate',url='https://example.org/')
        check('automatic HttpOnly Secure Strict cookie',r.cookies[COOKIE]['httponly'] and r.cookies[COOKIE]['secure'] and r.cookies[COOKIE]['samesite']=='Strict')
        check('real original Chromium page',d['title']=='Seren test' and 'Original interactive page' in d['text'] and d['jpeg'].startswith('/9j/'))
        check('blocked private and cross-site script requests',not any('127.0.0.1' in x[0] or 'cross.example.net' in x[0] for x in calls))
        check('real stylesheet fetched',('https://example.org/style.css','stylesheet') in calls)
        r2=await c.post('/api/browser/interactive',json={'op':'navigate','tab':'1','url':'https://example.com/'},headers=headers)
        check('another session cannot take active viewport',r2.status==429)
        d,_=await send('click',x=40,y=100)
        check('real DOM button click', 'Changed by real click' in d['text'])
        # Tab moves focus from the clicked button to the search input.
        await send('key',key='Tab');d,_=await send('text',text='hello interactive')
        check('actual text input and DOM event', 'hello interactive' in d['text'])
        before=d['jpeg'];d,_=await send('scroll',x=500,y=500,dy=800)
        check('actual scrolling changes frame',before!=d['jpeg'])
        d,_=await send('navigate',url='https://example.org/second')
        check('navigate second document',d['title']=='Second')
        d,_=await send('back');check('native history back',d['title']=='Seren test')
        d,_=await send('forward');check('native history forward',d['title']=='Second')
        d,_=await send('navigate',tab='2',url='https://example.org/')
        check('separate tab native page',d['tab']=='2' and d['title']=='Seren test')
        d,_=await send('snapshot');check('first tab retained',d['title']=='Second')
        await send('key',key='Control+L',status=400);check('arbitrary key chord denied',True)
        await send('evaluate',status=400);check('arbitrary code denied',True)
        await send('click',x=960,y=0,status=400);check('out of viewport rejected',True)
        d,_=await send('close',tab='2');check('close native tab',d['state']=='closed')
        d,_=await send('navigate',url='https://example.org/redirect')
        check('safe redirect reaches actual final Chromium origin',d['url']=='https://example.com/second' and d['title']=='Second')
        check('each redirect fetched exactly once',calls.count(('https://example.org/redirect','document'))==1 and calls.count(('https://example.com/redirect2','document'))==1 and calls.count(('https://example.com/second','document'))==1)
        before=len(calls)
        d,_=await send('navigate',url='https://example.org/unsafe-redirect',status=502)
        check('unsafe redirect rejected before destination request',d['error']=='redirect_address_denied' and len(calls)==before+1)
        r=await c.post('/api/browser/end',headers=headers,cookies=cookie);check('session explicit close',r.status==200)
        await send('snapshot',status=410);check('expired session cannot snapshot',True)
    print('TOTAL',len(checks))
asyncio.run(main())
