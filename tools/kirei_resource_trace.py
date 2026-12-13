import asyncio, collections, time, json
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from interactive_browser import Session, guarded_get, safe_error
URL='https://kireibd.com/'
class Scan(HTMLParser):
    def __init__(self):super().__init__();self.head=True;self.resources=collections.Counter();self.blocking=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='body':self.head=False
        if tag=='script' and d.get('src'):
            self.resources['external_script']+=1
            if self.head and 'async' not in d and 'defer' not in d and d.get('type')!='module':self.blocking.append(urlsplit(urljoin(URL,d['src'])).path)
        if tag=='link':self.resources['link_'+str(d.get('rel',''))]+=1
        if tag=='img':self.resources['image']+=1
async def main():
    st,h,b=await guarded_get(URL,'document')
    p=Scan();p.feed(b.decode('utf-8','replace'));print('HTML_SCAN',json.dumps({'bytes':len(b),'resources':p.resources,'head_blocking':p.blocking}),flush=True)
    records=[]
    async def fetch(url,kind):
        start=time.monotonic()
        rec={'kind':kind,'host':urlsplit(url).hostname}
        try:
            status,headers,body=await guarded_get(url,kind);rec.update(status=status,bytes=len(body));return status,headers,body
        except Exception as e:rec['error']=safe_error(e);raise
        finally:rec['ms']=round((time.monotonic()-start)*1000);records.append(rec)
    s=Session(fetch);await s.start()
    try:
        d=await asyncio.wait_for(s.execute({'op':'navigate','tab':'1','url':URL}),30)
        print('RESULT',json.dumps({'title':d['title'],'textLength':len(d['text']),'rendering':d['rendering']}),flush=True)
    except Exception as e:print('RESULT',json.dumps({'error':safe_error(e),'stage':s.stage,'requests':s.op_requests,'blocked':s.blocked_resources,'bytes':s.op_bytes}),flush=True)
    finally:await s.close()
    print('RESOURCE_TRACE',json.dumps(records),flush=True)
asyncio.run(main())
