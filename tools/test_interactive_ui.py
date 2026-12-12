import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
writer=(ROOT/'app/js/deterministic-v1.mjs').read_text().replace('export function ','function ')
source=(ROOT/'app/js/native-browser.mjs').read_text().split('\n',1)[1].replace('export function ','function ')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('SEREN_CHROMIUM') or None)
    page=b.new_page(viewport={'width':1200,'height':900})
    page.set_content('<main id="host"></main>')
    page.add_script_tag(content=writer+'\n'+source+"""\nwindow.calls=[];window.fetch=async(path,options)=>{const d=options.body?JSON.parse(options.body):{};calls.push({path,d,credentials:options.credentials,headers:options.headers});if(path.endsWith('/end')||d.op==='close')return {ok:true,json:async()=>({state:'closed'})};return {ok:true,json:async()=>({state:'loaded',tab:d.tab,url:d.url||'https://example.org/',title:'Fixture title',text:'A real source receipt is a useful record. The current page has deterministic evidence. Another sentence gives supporting details.',jpeg:'/9j/AAAA',width:960,height:640,httpStatus:200})}};window.ui=createNativeBrowser(document,{close:()=>{},orbit:()=>document.createElement('div')});ui.render(document.getElementById('host'),[]);""")
    checks=[]
    def check(name,condition):assert condition,name;checks.append(name);print('PASS',name)
    a=page.get_by_role('textbox',name='Website address');a.fill('example.org');page.get_by_role('button',name='Go',exact=True).click();page.wait_for_function("document.querySelector('.nb-status').textContent.includes('HTTP 200')")
    check('Go immediately starts browser',page.evaluate('calls[0].d.op')=='navigate')
    check('automatic cookie and no key',page.evaluate('calls[0].credentials')=='same-origin' and page.evaluate('calls[0].headers.Authorization===undefined') and not page.locator('input[type=password]').count())
    check('actual frame inside app',page.get_by_label('Interactive website viewport; click, scroll or use keyboard').count()==1)
    check('intelligent summary from same page', 'Source-grounded summary' in page.locator('.nb-intelligence').inner_text())
    page.get_by_role('button',name='Bookmark address').click();check('session bookmark preserved',page.get_by_role('button',name='Bookmark address').get_attribute('aria-pressed')=='true')
    page.get_by_role('button',name='Original',exact=True).click();check('Original retains viewport without external link',page.locator('.nb-live-frame').count()==1 and not page.locator('a[target=_blank]').count())
    page.get_by_role('button',name='↓ Scroll').click();page.wait_for_function("calls.at(-1).d.op==='scroll'");check('scroll relayed',page.evaluate('calls.at(-1).d.dy')==500)
    page.get_by_role('textbox',name='Text for focused webpage field').fill('hello');page.get_by_role('button',name='Type',exact=True).click();page.wait_for_function("calls.at(-1).d.op==='text'");check('text relayed',page.evaluate('calls.at(-1).d.text')=='hello')
    page.get_by_role('button',name='Back',exact=True).click();page.wait_for_function("calls.at(-1).d.op==='back'");check('native back relayed',True)
    page.get_by_role('button',name='New browser tab').click();check('tab created',page.locator('.nb-tab').count()==2)
    check('free tab cap',page.get_by_role('button',name='New browser tab').is_disabled())
    a.fill('https://127.0.0.1/');page.get_by_role('button',name='Go',exact=True).click();check('local IP rejected','valid public HTTPS' in page.locator('.nb-status').inner_text())
    page.get_by_role('button',name='Close tab 2').click();page.get_by_role('button',name='Intelligent',exact=True).click()
    with page.expect_download() as d:page.get_by_role('button',name='Export page evidence').click()
    result=json.loads(Path(d.value.path()).read_text());check('receipt export',result['url']=='https://example.org/' and 'jpeg' not in result and 'summary' in result)
    page.get_by_role('button',name='End browser session').click();page.wait_for_function("calls.at(-1).path.endsWith('/end')");check('session ends and frame clears',not page.locator('.nb-live-frame').count())
    b.close();print('TOTAL',len(checks))
