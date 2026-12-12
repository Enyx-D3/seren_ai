"""Fixed public-page canary for NB-CP008.2; no proxy, no credential or TLS bypass."""
import asyncio
import json
import os
import platform
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
from browser_host import BrowserHost

OUT = Path('live-receipts')
URLS = ('https://example.org/', 'https://example.com/')

async def main():
    OUT.mkdir(exist_ok=True)
    receipt = {'checkpoint':'NB-CP008.2', 'commit':os.getenv('GITHUB_SHA'),
               'runner':platform.platform(), 'checks':[], 'navigations':[], 'status':'FAIL'}
    def check(name, passed):
        receipt['checks'].append({'name':name,'pass':bool(passed)})
        print(('PASS ' if passed else 'FAIL ')+name, flush=True)
        if not passed:
            raise AssertionError(name)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.getenv('SEREN_CHROMIUM') or p.chromium.executable_path)
            receipt['browserVersion'] = browser.version
            try:
                context = await browser.new_context(accept_downloads=False, ignore_https_errors=False)
                host = BrowserHost(context)
                tab = (await host.execute({'op':'new_tab'}))['tab']
                async def load(op, expected, **params):
                    result = await host.execute({'op':op,'tab':tab,**params})
                    receipt['navigations'].append(result)
                    print(json.dumps(result,ensure_ascii=True),flush=True)
                    check(op+' '+expected+' actual successful HTTPS response',result.get('state')=='loaded' and 200<=result.get('httpStatus',0)<300 and result.get('url')==expected)
                    check(op+' '+expected+' expected rendered DOM', 'Example Domain' in result.get('title','') and 'documentation examples' in result.get('text','').lower() and 'without needing permission' in result.get('text','').lower() and len(result['text'])>50)
                    snap = await host.execute({'op':'snapshot','tab':tab})
                    check(op+' '+expected+' exact current receipt',snap==result)
                    path=OUT/(str(len(receipt['navigations']))+'-'+op+'.png')
                    await host.tabs[tab].screenshot(path=str(path),timeout=10000)
                    check(op+' screenshot PNG',path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
                await load('navigate',URLS[0],url=URLS[0])
                await load('navigate',URLS[1],url=URLS[1])
                await load('back',URLS[0])
                await load('forward',URLS[1])
                await load('reload',URLS[1])
                await host.execute({'op':'stop','tab':tab})
                try:
                    await host.execute({'op':'snapshot','tab':tab})
                except ValueError as e:
                    check('stop invalidates receipt',str(e)=='no_current_successful_navigation')
                else:
                    check('stop invalidates receipt',False)
                await host.execute({'op':'close_tab','tab':tab})
                check('all tabs closed',not host.tabs and not context.pages)
                await context.close()
                receipt['status']='PASS'
            finally:
                await browser.close()
    except Exception as e:
        receipt['error']=str(e).splitlines()[0]
        raise
    finally:
        receipt['passed']=sum(x['pass'] for x in receipt['checks'])
        receipt['total']=len(receipt['checks'])
        (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')

if __name__=='__main__':
    asyncio.run(main())
