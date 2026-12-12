"""One-shot real hosted user flow. Uses only the public cookie session, never an access key."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ORIGIN='https://seren7-native-browser-pilot-br7n.onrender.com'
FIXTURE=ORIGIN+'/phase01-fixture.html'
OUT=Path('hosted-receipts');OUT.mkdir(exist_ok=True)
checks=[]
def check(name,predicate):
    assert predicate,name
    checks.append(name);print('PASS',name,flush=True)
def receipt():
    (OUT/'receipt.json').write_text(json.dumps({'url':ORIGIN,'checks':checks,'status':'PASS' if len(checks)==13 else 'incomplete'},indent=2))
with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={'width':1440,'height':1000})
    page=context.new_page()
    page.set_default_timeout(60000)
    try:
        page.goto(ORIGIN,wait_until='domcontentloaded',timeout=90000)
        page.locator('#railWeb').click()
        page.locator('.nb-shell').wait_for()
        check('real Seren7 browser opened',page.get_by_role('textbox',name='Website address').is_visible())
        check('no access key or password control',page.locator('.nb-shell input[type=password]').count()==0 and 'Pilot access key' not in page.locator('.nb-shell').inner_text())
        def settled():
            page.wait_for_function("!document.querySelector('.nb-status').textContent.includes('Working in browser')")
            status=page.locator('.nb-status').inner_text()
            assert 'Live browser' in status,status
        def go(url):
            page.get_by_role('textbox',name='Website address').fill(url)
            page.get_by_role('button',name='Go',exact=True).click()
            settled()
        def click_frame(x,y):
            img=page.locator('.nb-live-frame')
            img.scroll_into_view_if_needed()
            page.wait_for_function("document.querySelector('.nb-live-frame')?.naturalWidth===960")
            box=img.bounding_box()
            # Image border is 1px.
            img.click(position={'x':1+x*(box['width']-2)/960,'y':1+y*(box['height']-2)/640})
            settled()
        go(FIXTURE)
        check('keyless hosted real HTTP 200', 'HTTP 200' in page.locator('.nb-status').inner_text())
        cookies=[c for c in context.cookies() if c['name']=='__Host-seren-browser']
        check('internal secure cookie',len(cookies)==1 and cookies[0]['httpOnly'] and cookies[0]['secure'] and cookies[0]['sameSite']=='Strict')
        page.get_by_role('button',name='Original',exact=True).click()
        check('Original internal real viewport',page.locator('.nb-live-frame').is_visible() and not page.locator('.nb-page a[target=_blank]').count())
        page.screenshot(path=str(OUT/'01-original.png'))
        click_frame(110,120)
        page.get_by_role('button',name='Intelligent',exact=True).click()
        check('native publisher click changes actual DOM','Real interaction passed' in page.locator('.nb-page pre').text_content())
        check('intelligence reads same changed DOM','Source-grounded summary' in page.locator('.nb-intelligence').inner_text())
        page.screenshot(path=str(OUT/'02-intelligent.png'))
        page.get_by_role('button',name='Original',exact=True).click()
        click_frame(110,190)
        page.get_by_role('textbox',name='Text for focused webpage field').fill('hosted browser verified')
        page.get_by_role('button',name='Type',exact=True).click();settled()
        page.get_by_role('button',name='Intelligent',exact=True).click()
        check('native input changes page DOM','hosted browser verified' in page.locator('.nb-page pre').text_content())
        page.get_by_role('button',name='Original',exact=True).click()
        before=page.locator('.nb-live-frame').get_attribute('src')
        page.get_by_role('button',name='↓ Scroll').click();settled()
        check('scroll updates native viewport',page.locator('.nb-live-frame').get_attribute('src')!=before)
        page.get_by_role('button',name='↑ Scroll').click();settled()
        click_frame(120,288)
        check('native hyperlink changes page',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE+'?second=1')
        page.get_by_role('button',name='Back',exact=True).click();settled()
        check('native browser history',page.get_by_role('textbox',name='Website address').input_value()==FIXTURE)
        go('https://enyx-d3.github.io/seren_ai/')
        check('real separate public domain loads','HTTP 200' in page.locator('.nb-status').inner_text() and page.get_by_role('textbox',name='Website address').input_value()=='https://enyx-d3.github.io/seren_ai/')
        page.screenshot(path=str(OUT/'03-external-public-site.png'))
        page.get_by_role('button',name='End browser session').click()
        check('session ends without credential input',page.locator('.nb-live-frame').count()==0)
    finally:
        receipt()
        try:context.request.post(ORIGIN+'/api/browser/end',headers={'Origin':ORIGIN},timeout=10000)
        except Exception:pass
        browser.close()
print('TOTAL',len(checks))
