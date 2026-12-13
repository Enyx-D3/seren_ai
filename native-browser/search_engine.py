"""Optional general-search provider. Key-free encyclopedia fallback remains client-side."""
import asyncio
import json
import re
import socket
import time
from collections import OrderedDict
from exa_provider import exa_search
import aiohttp
from aiohttp import web
from public_document import public_url, resolve_public, PinnedResolver

HOST='api.search.brave.com'
URL='https://'+HOST+'/res/v1/web/search'

def normalize(data):
    rows=[];seen=set()
    if not isinstance(data,dict) or not isinstance(data.get('web'),dict):return rows
    items=data['web'].get('results')
    if not isinstance(items,list):return rows
    for item in items[:32]:
        if not isinstance(item,dict):continue
        if not all(isinstance(item.get(k),str) for k in ('title','url','description')):continue
        try:url=public_url(item['url'])
        except (ValueError,TypeError):continue
        title=' '.join(re.sub(r'<[^>]*>',' ',item['title'][:4000]).split())[:180]
        excerpt=' '.join(re.sub(r'<[^>]*>',' ',item['description'][:6000]).split())[:1100]
        if title and excerpt and url not in seen:seen.add(url);rows.append({'title':title,'url':url,'excerpt':excerpt})
        if len(rows)>=8:break
    return rows

async def brave_search(query,key):
    ips=await resolve_public(HOST)
    connector=aiohttp.TCPConnector(resolver=PinnedResolver(HOST,ips),family=socket.AF_INET,use_dns_cache=False,force_close=True,limit=1)
    async with aiohttp.ClientSession(connector=connector,trust_env=False,cookie_jar=aiohttp.DummyCookieJar(),auto_decompress=False,timeout=aiohttp.ClientTimeout(total=8)) as s:
        async with s.get(URL,params={'q':query,'count':'8','safesearch':'moderate'},headers={'Accept':'application/json','Accept-Encoding':'identity','X-Subscription-Token':key},allow_redirects=False) as r:
            if r.status!=200:raise ValueError('provider_http_'+str(r.status))
            if r.content_type!='application/json' or r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('provider_format')
            data=bytearray()
            async for chunk in r.content.iter_chunked(32768):
                if len(data)+len(chunk)>1_000_000:raise ValueError('provider_size')
                data.extend(chunk)
            return normalize(json.loads(data))

def install_search(app,origin,*,key='',provider=brave_search,exa_key='',exa_provider=exa_search,exa_limit=50):
    # Process-local pilot guard. The provider's free-tier/key budget is the
    # authoritative account-wide limit; a process restart resets this guard.
    gate=asyncio.Lock();last=0.;attempts=0;blocked=False;cache=OrderedDict()
    exa_limit=max(0,min(2500,int(exa_limit)))
    def reply(payload,status=200):return web.json_response(payload,status=status,headers={'Cache-Control':'no-store'})
    async def run(request):
        nonlocal last,attempts,blocked
        if request.headers.get('Origin',origin)!=origin or request.headers.get('Sec-Fetch-Site')=='cross-site':return reply({'error':'origin_denied'},403)
        params=request.rel_url.query
        q=params.get('q','').strip()
        if set(params)!={'q'} or len(params.getall('q',[]))!=1 or not 1<=len(q)<=400:return reply({'error':'invalid_query'},400)
        if not exa_key and not key:return reply({'error':'general_search_not_configured'},503)
        if exa_key:
            now=time.monotonic()
            saved=cache.get(q)
            if saved and now-saved[0]<120:
                cache.move_to_end(q)
                return reply({'provider':'Exa Search','results':saved[1],'cached':True})
            cache.pop(q,None)
            if blocked or attempts>=exa_limit:return reply({'error':'exa_pilot_limit'},429)
        if gate.locked() or time.monotonic()-last<1:return reply({'error':'search_busy'},429)
        async with gate:
            last=time.monotonic()
            try:
                if exa_key:
                    if blocked or attempts>=exa_limit:return reply({'error':'exa_pilot_limit'},429)
                    attempts+=1
                    results=await asyncio.wait_for(exa_provider(q,exa_key),10)
                    if results:
                        cache[q]=(time.monotonic(),results)
                        while len(cache)>64:cache.popitem(last=False)
                    return reply({'provider':'Exa Search','results':results,'cached':False})
                return reply({'provider':'Brave Search','results':await asyncio.wait_for(provider(q,key),10)})
            except Exception as exc:
                if exa_key and isinstance(exc,ValueError) and str(exc) in ('exa_http_401','exa_http_402','exa_http_403'):
                    blocked=True
                return reply({'error':'provider_unavailable'},502)
    app.router.add_get('/api/research',run)
