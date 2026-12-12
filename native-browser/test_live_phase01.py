"""Real public fetch + production renderer canary; fails closed, no TLS/sandbox bypass."""
import asyncio
import json
from pathlib import Path
from pilot_service import capture

async def main():
    output=Path('phase01-live-receipts');output.mkdir(exist_ok=True)
    checks=[]
    try:
        for url,term in [('https://example.org/','documentation examples'),('https://www.iana.org/domains/reserved','example')]:
            result=await capture(url)
            checks.append({'url':url,'httpStatus':result['httpStatus'],'finalUrl':result['url'],'title':result['title'],'elapsedMs':result['elapsedMs'],'textLength':len(result['text']),'links':len(result['links'])})
            assert result['state']=='loaded' and result['requestedUrl']==url and result['httpStatus']==200 and term.lower() in result['text'].lower() and result['png'].startswith('iVBORw0KGgo'),checks[-1]
            import base64
            (output/(str(len(checks))+'.png')).write_bytes(base64.b64decode(result['png']))
            print('PASS',json.dumps(checks[-1]),flush=True)
    finally:
        (output/'receipt.json').write_text(json.dumps(checks,indent=2))
asyncio.run(main())
