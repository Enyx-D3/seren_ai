"""Independent, bounded HTML-to-text retrieval; never launches a browser."""
import asyncio
import time
from email.message import Message
from html.parser import HTMLParser
from urllib.parse import urljoin
from aiohttp import web
from public_document import fetch_document, public_url, MAX_BODY

MAX_TEXT = 100_000
SKIP = frozenset(('script','style','template','noscript','svg','head'))
BLOCK = frozenset(('p','div','section','article','main','header','footer','li','br','tr','h1','h2','h3','h4','h5','h6','blockquote','pre','hr'))

class DocumentText(HTMLParser):
    def __init__(self,url):
        super().__init__(convert_charrefs=True)
        self.url=url; self.parts=[]; self.size=0; self.skip=[]; self.in_title=False
        self.title=[]; self.title_size=0; self.links=[]; self.seen=set(); self.anchor=None
    def append(self,text):
        if self.size>=MAX_TEXT:return
        text=text[:MAX_TEXT-self.size];self.parts.append(text);self.size+=len(text)
    def handle_starttag(self,tag,attrs):
        if tag=='title' and (not self.skip or self.skip==['head']):self.in_title=True
        if tag in SKIP:self.skip.append(tag)
        if self.skip:return
        if tag in BLOCK:self.append('\n')
        if tag=='a':
            self.anchor=None
            try:
                href=dict(attrs).get('href')
                if href and len(self.links)<60:self.anchor=[public_url(urljoin(self.url,href)),[]]
            except (ValueError,TypeError):pass
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
        if self.skip:
            if tag==self.skip[-1]:self.skip.pop()
            return
        if tag in BLOCK:self.append('\n')
        if tag=='a' and self.anchor:
            href,parts=self.anchor;self.anchor=None
            label=' '.join(''.join(parts).split())[:200]
            if label and href not in self.seen and len(self.links)<60:
                self.seen.add(href);self.links.append({'url':href,'title':label})
    def handle_data(self,data):
        if self.in_title and self.title_size<500:
            part=data[:500-self.title_size];self.title.append(part);self.title_size+=len(part)
        if self.skip or self.in_title:return
        self.append(data)
        if self.anchor and len(self.anchor[1])<20:self.anchor[1].append(data[:200])
    def result(self):
        return (' '.join(''.join(self.title).split())[:500], '\n'.join(s for line in ''.join(self.parts).splitlines() if (s:=' '.join(line.split())))[:MAX_TEXT], self.links)

async def read_page(raw, *, fetcher=fetch_document):
    requested=public_url(raw);started=time.monotonic()
    doc=await fetcher(requested);url=public_url(doc['url'])
    if doc['httpStatus']!=200 or len(doc['body'])>MAX_BODY:raise ValueError('invalid_document')
    mime=Message();mime['Content-Type']=doc['mime']
    if mime.get_content_type() not in ('text/html','application/xhtml+xml'):raise ValueError('html_document_required')
    try:html=doc['body'].decode(mime.get_content_charset() or 'utf-8',errors='replace')
    except LookupError:html=doc['body'].decode('utf-8',errors='replace')
    parser=DocumentText(url);parser.feed(html);parser.close();title,text,links=parser.result()
    if not text:raise ValueError('empty_document')
    return {'engine':'fetch','state':'fetched','requestedUrl':requested,'url':url,'title':title,'text':text,'links':links,'httpStatus':200,
            'elapsedMs':round((time.monotonic()-started)*1000,2),'scope':'Public HTML text extraction, not a rendered page or independently verified facts.'}

ERRORS=frozenset(('invalid_document','empty_document','html_document_required','document_size_limit','unsupported_content_encoding','redirect_loop','redirect_limit','nonpublic_dns_answer','dns_answer_limit','public_https_hostname_required','invalid_address','ip_literals_denied'))
def fetch_error(exc):
    if isinstance(exc,asyncio.TimeoutError):return 'fetch_timeout'
    if isinstance(exc,ValueError):
        code=str(exc)
        if code in ERRORS or (code.startswith('upstream_http_') and code[14:].isdigit() and 100<=int(code[14:])<=599):return code
    return 'fetch_unavailable'

def install_fetch(app,origin,*,reader=read_page):
    gate=asyncio.Lock();last=0.
    def reply(payload,status=200):return web.json_response(payload,status=status,headers={'Cache-Control':'no-store'})
    async def run(request):
        nonlocal last
        if request.headers.get('Origin')!=origin:return reply({'error':'origin_denied'},403)
        try:
            data=await request.json()
            if not isinstance(data,dict) or set(data)!={'url'}:raise ValueError('bad_request')
            url=public_url(data['url'])
        except (ValueError,TypeError,KeyError):return reply({'error':'public_https_address_required'},400)
        if gate.locked() or time.monotonic()-last<0.5:return reply({'error':'fetch_busy'},429)
        async with gate:
            last=time.monotonic()
            try:return reply(await asyncio.wait_for(reader(url),20))
            except Exception as exc:
                code=fetch_error(exc);print('fetch_error '+code,flush=True);return reply({'error':code},502)
    app.router.add_post('/api/browser/fetch',run)
