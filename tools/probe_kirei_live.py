import urllib.request as u, urllib.error as e, http.cookiejar, json, time
origin='https://seren7-native-browser-pilot-br7n.onrender.com'
target='https://kireibd.com/'
client=u.build_opener(u.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def post(path,body):
    start=time.monotonic()
    try:
        with client.open(u.Request(origin+path,data=json.dumps(body).encode(),headers={'Origin':origin,'Content-Type':'application/json'}),timeout=95) as r:
            status=r.status; d=json.load(r)
    except e.HTTPError as ex:
        status=ex.code; d=json.load(ex)
    except Exception as ex:
        print('PROBE',json.dumps({'path':path,'transportError':type(ex).__name__}),flush=True);return {}
    print('PROBE',json.dumps({'path':path,'status':status,'error':d.get('error'),'httpStatus':d.get('httpStatus'),'url':d.get('url'),'title':d.get('title'),'textLength':len(d.get('text','')),'ms':round((time.monotonic()-start)*1000)}),flush=True)
    return d
post('/api/browser/fetch',{'url':target})
try:
    post('/api/browser/interactive',{'op':'navigate','tab':'1','url':target})
finally:
    post('/api/browser/end',{})
# Independent network probe, same documented Seren7 user agent, no impersonation.
try:
    start=time.monotonic()
    with u.urlopen(u.Request(target,headers={'User-Agent':'Seren7-PublicBrowser/1.0','Accept-Encoding':'identity'}),timeout=15) as r:
        body=r.read(2000001)
        print('DIRECT',json.dumps({'status':r.status,'url':r.url,'encoding':r.headers.get('Content-Encoding'),'mime':r.headers.get('Content-Type'),'bytes':len(body),'ms':round((time.monotonic()-start)*1000),'scripts':body.count(b'<script'),'nextjs':b'/_next/' in body}),flush=True)
except e.HTTPError as ex:print('DIRECT',json.dumps({'status':ex.code}),flush=True)
except Exception as ex:print('DIRECT',json.dumps({'error':type(ex).__name__}),flush=True)
