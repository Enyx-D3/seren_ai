import asyncio,json,base64
from pathlib import Path
from interactive_browser import Session,guarded_get,safe_error
async def main():
    s=Session(guarded_get);await s.start()
    try:
        d=await asyncio.wait_for(s.execute({'op':'navigate','tab':'1','url':'https://kireibd.com/'}),25)
        print('KIREI_CANDIDATE',json.dumps({'title':d['title'],'url':d['url'],'textLength':len(d['text']),'httpStatus':d['httpStatus'],'rendering':d['rendering']}),flush=True)
        assert d['httpStatus']==200 and 'kirei' in d['title'].lower() and len(d['text'])>500
        Path('/srv/priority-receipts/kirei.jpg').write_bytes(base64.b64decode(d['jpeg']))
        sc=await s.execute({'op':'scroll','tab':'1','x':480,'y':320,'dy':500})
        assert sc['jpeg']!=d['jpeg']
        print('KIREI_SCROLL PASS',flush=True)
    except Exception as e:
        print('KIREI_CANDIDATE_FAIL',safe_error(e),'stage',s.stage,'requests',s.op_requests,'bytes',s.op_bytes,'blocks',dict(s.block_reasons),flush=True)
        raise
    finally:await s.close()
asyncio.run(main())
