import asyncio
import tempfile
from pathlib import Path
from aiohttp.test_utils import TestClient, TestServer
from pilot_service import make_app, ALLOWED

async def main():
    calls=[]
    async def fixture(url):
        calls.append(url)
        return {'state':'loaded','url':url,'httpStatus':200,'text':'controlled fixture'}
    with tempfile.TemporaryDirectory() as root:
        Path(root,'index.html').write_text('<h1>Fixture</h1>')
        origin='https://pilot.example.org'; key='x'*40
        async with TestClient(TestServer(make_app(key,origin,root,fixture))) as client:
            count=0
            async def check(name, expected, **kw):
                nonlocal count
                r=await client.post('/api/browser/capture',**kw); assert r.status==expected,(name,r.status,await r.text());count+=1;print('PASS',name)
            headers={'Origin':origin,'Authorization':'Bearer '+key}
            url={'url':'https://example.org/'}
            await check('no origin',403,json=url)
            await check('cross origin',403,json=url,headers={**headers,'Origin':'https://bad.example'})
            await check('missing key',401,json=url,headers={'Origin':origin})
            await check('wrong key',401,json=url,headers={**headers,'Authorization':'Bearer invalid'})
            await check('private IP',400,json={'url':'https://127.0.0.1/'},headers=headers)
            await check('unlisted site',400,json={'url':'https://example.net/'},headers=headers)
            await check('query injection',400,json={'url':'https://example.org/?x=1'},headers=headers)
            await check('extra command',400,json={**url,'op':'evaluate'},headers=headers)
            await check('nonstring address',400,json={'url':[]},headers=headers)
            await check('malformed JSON',400,data='bad',headers=headers)
            assert calls==[]
            await check('authenticated capture',200,json=url,headers=headers)
            assert calls==[url['url']]
            await check('rate limit',429,json=url,headers=headers)
            r=await client.get('/api/browser/health'); assert r.status==200 and set((await r.json())['allowed'])==ALLOWED;count+=1;print('PASS health')
            r=await client.get('/');assert r.status==200 and 'Fixture' in await r.text();count+=1;print('PASS static app')
            print('TOTAL',count)
asyncio.run(main())
