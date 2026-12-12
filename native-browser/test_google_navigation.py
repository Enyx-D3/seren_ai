"""Single real Google navigation. No retries, no CAPTCHA or site-access bypass."""
import asyncio,json
from urllib.parse import urlsplit
from interactive_browser import Session,guarded_get,safe_error

async def main():
    hops=[]
    async def observed(url,kind):
        try:
            status,headers,body=await guarded_get(url,kind)
            if kind=='document':
                hops.append({'host':urlsplit(url).hostname,'status':status})
            return status,headers,body
        except Exception as exc:
            if kind=='document':hops.append({'host':urlsplit(url).hostname,'error':safe_error(exc)})
            raise
    session=Session(observed)
    receipt={'site':'google.com','status':'failed'}
    try:
        await session.start()
        result=await asyncio.wait_for(session.execute({'op':'navigate','tab':'1','url':'https://google.com/'}),25)
        receipt.update({'host':urlsplit(result['url']).hostname,'title':result['title'],'httpStatus':result['httpStatus'],'textLength':len(result['text'])})
        assert result['httpStatus']==200 and result['jpeg'].startswith('/9j/'),'missing successful render'
        assert result['title'].strip().lower()=='google','homepage not confirmed (consent or other interstitial is not success)'
        assert 'unusual traffic' not in result['text'].lower(),'site access challenge'
        receipt['status']='passed'
    except Exception as exc:
        receipt['error']=safe_error(exc)
    finally:
        receipt['documentHops']=hops
        print('GOOGLE_COMPATIBILITY '+json.dumps(receipt),flush=True)
        await session.close()
    if receipt['status']!='passed':raise SystemExit(1)
asyncio.run(main())
