import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
writer=(ROOT/'app/js/deterministic-v1.mjs').read_text().replace('export function ', 'function ')
source=(ROOT/'app/js/native-browser.mjs').read_text().split('\n',1)[1].replace('export function ','function ')
css=(ROOT/'app/css/native-browser.css').read_text()
OUT=Path(os.environ.get('SEREN_UI_OUTPUT',str(ROOT)))
OUT.mkdir(parents=True,exist_ok=True)
fixture_text='This controlled document contains a deliberately measurable statement for extraction. It has four sentences describing the source and its independent limitations. The browser retrieves document text and exposes the receipt to the intelligent lens. An exact summary can be verified against this original material.'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('SEREN_CHROMIUM') or None)
    page=browser.new_page(viewport={'width':1200,'height':850},accept_downloads=True)
    page.set_content('<style>'+css+'</style><main id="host"></main>')
    page.add_script_tag(content=writer+'\n'+source+"\nwindow.calls=[]; window.fixtureText="+json.dumps(fixture_text)+"; window.fetch=async(path,options)=>{const {url}=JSON.parse(options.body);window.calls.push({url,auth:options.headers.Authorization});return {ok:true,json:async()=>({state:'loaded',requestedUrl:url,url,httpStatus:200,title:'Fixture '+new URL(url).hostname,text:fixtureText,links:[{url:'https://example.com/',title:'Second document'}],png:'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jZ8sAAAAASUVORK5CYII=',elapsedMs:10,scope:'controlled fixture'})}};window.ui=createNativeBrowser(document,{close:()=>{},orbit:()=>document.createElement('div')});ui.render(document.getElementById('host'),[]);")
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name);print('PASS',name)
    addr=page.get_by_role('textbox',name='Website address')
    addr.fill('example.org');page.get_by_role('button',name='Go',exact=True).click()
    check('Go prompts for key, no unauthenticated fetch',page.evaluate('calls.length')==0 and 'access key' in page.locator('.nb-status').inner_text())
    page.get_by_label('Pilot access key').fill('x'*40);page.get_by_role('button',name='Connect and load').click()
    page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('authenticated Go capture',page.evaluate('calls[0].url')=='https://example.org/' and page.evaluate('calls[0].auth')=='Bearer '+'x'*40)
    check('intelligent source actual receipt', 'Fixture example.org' in page.locator('.nb-intelligence').inner_text())
    check('deterministic extractive summary', 'Page text line' in page.locator('.nb-intelligence').inner_text() and fixture_text.split('.')[0] in page.locator('.nb-intelligence').inner_text())
    check('no outdated unsupported message','Native webpage rendering is not available' not in page.locator('.nb-page').inner_text())
    with page.expect_download() as d:page.get_by_role('button',name='Export page evidence').click()
    exported=json.loads(Path(d.value.path()).read_text());check('export actual receipt with summary, not screenshot',exported['url']=='https://example.org/' and 'png' not in exported and exported['summary']['evidence'])
    page.get_by_role('button',name='Original',exact=True).click()
    check('original lens real publisher link',page.get_by_role('link',name='Open original website ↗').get_attribute('href')=='https://example.org/' and page.get_by_role('link',name='Open original website ↗').get_attribute('target')=='_blank')
    check('original read-only preview',page.get_by_alt_text('Rendered document preview').is_visible() and 'read-only' in page.locator('.nb-page').inner_text())
    page.get_by_role('button',name='Second document').click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('link navigation auto capture',page.evaluate('calls.at(-1).url')=='https://example.com/')
    page.get_by_role('button',name='Back',exact=True).click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('back actual capture',page.evaluate('calls.at(-1).url')=='https://example.org/')
    page.get_by_role('button',name='Forward',exact=True).click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('forward actual capture',page.evaluate('calls.at(-1).url')=='https://example.com/')
    n=page.evaluate('calls.length');page.get_by_role('button',name='Reload live document').click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('reload actual fetch',page.evaluate('calls.length')==n+1)
    page.get_by_role('button',name='New browser tab').click();check('tab state preserved',page.locator('.nb-tab').count()==2)
    addr.fill('https://127.0.0.1/');page.get_by_role('button',name='Go',exact=True).click();check('private IP rejected before call','valid public HTTPS address' in page.locator('.nb-status').inner_text())
    addr.fill('www.iana.org/domains/reserved');page.get_by_role('button',name='Go',exact=True).click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('new public domain auto captures',page.evaluate('calls.at(-1).url')=='https://www.iana.org/domains/reserved')
    page.get_by_role('button',name='Intelligent',exact=True).click();page.screenshot(path=str(OUT/'phase01-ui-fixture.png'))
    page.get_by_role('button',name='Disconnect browser session').click();check('disconnect clears evidence and key',page.get_by_label('Pilot access key').input_value()=='' and not page.locator('.nb-intelligence').get_by_text('Source-grounded summary').count())
    check('key never local storage',page.evaluate("(()=>{try{return localStorage.length===0}catch{return true}})()"))
    browser.close()
    print('TOTAL',len(checks));(OUT/'ui-test-receipt.json').write_text(json.dumps({'status':'PASS','scope':'Chromium component with mocked HTTP results, not live deployment','checks':checks},indent=2))
