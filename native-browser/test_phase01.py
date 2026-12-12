"""Local unit and API contract tests; no live network or mocked PASS promotion."""
import asyncio
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch
from aiohttp.test_utils import TestClient, TestServer
from public_document import public_url, public_ipv4, PinnedResolver, fetch_document, MAX_BODY
from pilot_service import make_app, run_startup_canary, CANARY_URL

count=0
def check(label, predicate):
    global count
    assert predicate,label
    count+=1;print('PASS',label)
def rejects(label,fn):
    try:fn()
    except (ValueError,TypeError):check(label,True)
    else:check(label,False)

class FakeResponse:
    def __init__(self,status=200,location=None,body=b'<html>safe</html>',size=None,mime='text/html',encoding='identity'):
        self.status=status;self.headers={'Content-Type':mime,'Content-Encoding':encoding}
        if location:self.headers['Location']=location
        self.content_type=mime;self.content_length=size;self.body=body;self.content=self
    async def __aenter__(self):return self
    async def __aexit__(self,*a):pass
    async def iter_chunked(self,n):
        for i in range(0,len(self.body),n):yield self.body[i:i+n]

async def main():
    check('normalize fragment and default port',public_url('https://example.org:443/a?q=1#x')=='https://example.org/a?q=1')
    for url in ['http://example.org','file:///etc/passwd','https://127.0.0.1/','https://169.254.169.254/','https://[::1]/','https://2130706433/','https://localhost/','https://foo.local/','https://foo.internal/','https://foo.home.arpa/','https://user:pass@example.org/','https://example.org:80/','https://example.org\\@127.0.0.1','https://example.org./','https://example.org/\n','https://foo.1/','https://example.org:bad/']:
        rejects('deny '+repr(url),lambda u=url:public_url(u))
    for ip in ['10.0.0.1','127.0.0.1','172.16.0.1','192.168.0.1','169.254.169.254','100.64.0.1','0.0.0.0','224.1.1.1','240.0.0.1','192.0.2.1','::1']:
        rejects('deny DNS '+ip,lambda i=ip:public_ipv4(i))
    check('public IPv4',public_ipv4('93.184.215.14')=='93.184.215.14')
    rejects('mixed DNS fails closed',lambda:PinnedResolver('example.org',['93.184.215.14','127.0.0.1']))
    resolver=PinnedResolver('example.org',['93.184.215.14']); records=await resolver.resolve('example.org',443)
    check('pin exact validated address',records[0]['host']=='93.184.215.14' and records[0]['flags']==socket.AI_NUMERICHOST)
    try:await resolver.resolve('other.example.org',443)
    except OSError:check('resolver rejects other host',True)
    else:check('resolver rejects other host',False)
    seen=[]; responses=[]
    class FakeSession:
        def __init__(self,**kw):
            assert kw['trust_env'] is False and kw['auto_decompress'] is False
            self.connector=kw['connector']
        async def __aenter__(self):return self
        async def __aexit__(self,*a):await self.connector.close()
        def get(self,url,**kw):
            assert kw['allow_redirects'] is False;seen.append(url);return responses.pop(0)
    async def dns(host):return ('93.184.215.14',)
    async def reject_fetch(label,resps,resolve=dns):
        responses[:]=resps;seen.clear()
        try:await fetch_document('https://example.org/',resolve=resolve)
        except ValueError:check(label,True)
        else:check(label,False)
    with patch('public_document.aiohttp.ClientSession',FakeSession):
        responses[:]=[FakeResponse(302,'https://example.com/'),FakeResponse()]
        r=await fetch_document('https://example.org/',resolve=dns);check('redirect re-resolved and result exact',r['url']=='https://example.com/' and seen==['https://example.org/','https://example.com/'])
        await reject_fetch('private redirect rejected before request',[FakeResponse(302,'https://127.0.0.1/')]);check('no private outbound request',len(seen)==1)
        await reject_fetch('HTTP downgrade denied',[FakeResponse(302,'http://example.com/')])
        await reject_fetch('redirect loop denied',[FakeResponse(302,'/')])
        await reject_fetch('redirect hop cap',[FakeResponse(302,'/1'),FakeResponse(302,'/2'),FakeResponse(302,'/3'),FakeResponse(302,'/4')])
        await reject_fetch('content length cap',[FakeResponse(size=MAX_BODY+1)])
        await reject_fetch('stream cap',[FakeResponse(body=b'a'*(MAX_BODY+1))])
        await reject_fetch('non-HTML denied',[FakeResponse(mime='application/octet-stream')])
        await reject_fetch('unexpected compression denied',[FakeResponse(encoding='gzip')])
        await reject_fetch('upstream HTTP failure',[FakeResponse(403)])
        async def bad_dns(host):return ('127.0.0.1',)
        await reject_fetch('private DNS denied before session',[],bad_dns);check('zero outbound on private DNS',not seen)
    calls=[]
    async def fixture(url):calls.append(url);return {'state':'loaded','requestedUrl':url,'url':url,'httpStatus':200,'text':'controlled fixture','links':[]}
    with tempfile.TemporaryDirectory() as root:
        Path(root,'index.html').write_text('<h1>Fixture</h1>');origin='https://pilot.example.org';key='x'*40
        async with TestClient(TestServer(make_app(key,origin,root,fixture))) as client:
            headers={'Origin':origin,'Authorization':'Bearer '+key};url={'url':'https://example.org/'}
            async def request(label,expected,**kw):
                response=await client.post('/api/browser/capture',**kw);check(label,response.status==expected);return response
            await request('no origin',403,json=url);await request('cross origin',403,json=url,headers={**headers,'Origin':'https://bad.example'})
            await request('missing key',401,json=url,headers={'Origin':origin});await request('wrong key',401,json=url,headers={**headers,'Authorization':'Bearer invalid'})
            await request('private IP request',400,json={'url':'https://127.0.0.1/'},headers=headers)
            await request('extra command denied',400,json={**url,'op':'evaluate'},headers=headers)
            await request('nonstring address',400,json={'url':[]},headers=headers)
            await request('malformed JSON',400,data='bad',headers=headers);check('denials never call renderer',not calls)
            await request('authenticated public page',200,json={'url':'https://www.iana.org/domains/reserved'},headers=headers);check('public path reached capture',calls==['https://www.iana.org/domains/reserved'])
            await request('rate limit',429,json=url,headers=headers)
            r=await client.get('/api/browser/health');check('health reports actual scope',r.status==200 and (await r.json())['mode']=='public-document')
            r=await client.get('/');check('static app',r.status==200 and 'Fixture' in await r.text())
    async def canary_fixture(url):
        calls.append(url)
        return {'state':'loaded','requestedUrl':url,'url':url,'httpStatus':200,'text':'controlled deployment canary fixture '*3,'png':'iVBORw0KGgoAAAA','elapsedMs':12.5}
    calls.clear()
    with tempfile.TemporaryDirectory() as root:
        Path(root,'index.html').write_text('<h1>Fixture</h1>')
        async with TestClient(TestServer(make_app(key,origin,root,canary_fixture))) as client:
            receipt=await run_startup_canary(str(client.make_url('/')).rstrip('/'),key,origin)
            check('one-shot canary uses real authenticated HTTP API',receipt['status']=='passed' and calls==[CANARY_URL])
            check('canary receipt contains no key or page text',key not in str(receipt) and 'controlled deployment' not in str(receipt))
            denied=await run_startup_canary(str(client.make_url('/')).rstrip('/'),'wrong',origin)
            check('canary cannot bypass authentication',denied=={'status':'failed','apiHttpStatus':401})
    print('TOTAL',count)
asyncio.run(main())
