import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { mkdir, writeFile, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';

const origin = process.env.SEREN_V1_TEST_URL || 'http://127.0.0.1:8799/';
const installedChrome = existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : chromium.executablePath();
const browser = await chromium.launch({ headless: true, executablePath: installedChrome, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 820 }, colorScheme:'dark', reducedMotion:'reduce' });
const receiptDir=process.env.SEREN_UI_RECEIPTS;
const visualReceipts=[];
async function snapshot(name){
  if(!receiptDir)return;
  await mkdir(receiptDir,{recursive:true});
  await page.evaluate(()=>document.fonts.ready);
  const metrics=await page.evaluate(()=>{const box=id=>{const n=document.getElementById(id);const r=n.getBoundingClientRect();return {hidden:n.hidden,width:r.width,height:r.height,x:r.x,y:r.y}};return {width:innerWidth,height:innerHeight,theme:document.documentElement.dataset.theme,bodyBackground:getComputedStyle(document.body).backgroundColor,workspaceAccent:getComputedStyle(document.getElementById('liveWorkspace')).getPropertyValue('--ws-accent').trim(),main:box('main'),workspace:box('liveWorkspace'),orb:box('orb')};});
  await page.screenshot({path:join(receiptDir,name+'.png'),animations:'disabled'});
  visualReceipts.push({name,...metrics});
  await writeFile(join(receiptDir,'layout-receipts.json'),JSON.stringify(visualReceipts,null,2)+'\n');
}
await page.route('**/api/research?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({
  provider: 'Brave Search', results: [{ title: 'Economic release', url: 'https://example.org/economy',
    excerpt: 'The example index changed from 2.1% to 2.3% in the reporting period.' }, {title:'Second release',url:'https://example.net/second',excerpt:'The example index changed from 2.1% to 2.5% in the reporting period.'}],
}) }));
const modelRequests = [];
page.on('request', request => {
  if (/\.(gguf)$|\/models\/parts\//i.test(new URL(request.url()).pathname)) modelRequests.push(request.url());
});

const source = [
  'Our team reviewed the launch plan on Monday and recorded three remaining release tasks.',
  'The source citation display must include original line numbers and preserve quantitative claims.',
  'January testing processed 120 reports per hour, February processed 155 reports per hour, and March processed 147 reports per hour.',
  'Shafi will review the desktop interface before the next release candidate is approved.',
].join('\n');

try {
  await page.goto(origin, { waitUntil: 'networkidle' });
  await page.locator('#modelLoadStatus').getByText('Deterministic V1 · no AI model required').waitFor();
  assert.equal(await page.locator('#modelName').innerText(), 'Perfect Summaries');
  assert.equal(await page.locator('#liveWorkspace').isHidden(),true,'initial workspace closed');
  await snapshot('01-premium-dark-shell');
  assert.equal(await page.locator('#navRail').isVisible(),true);
  assert.equal(await page.locator('#brandBar').count(),0,'global brand header removed');
  assert.ok((await page.locator('#main').boundingBox()).y<1,'no unused header gap');
  assert.ok((await page.locator('#navRail').boundingBox()).y<1,'rail starts at top');
  assert.equal(await page.locator('#sidebar').isVisible(),false);
  await page.locator('#railHistory').click();
  await page.locator('#sidebar').waitFor({state:'visible'});
  await page.locator('#collapseBtn').click();
  await page.locator('#sidebar').waitFor({state:'hidden'});
  await page.locator('#railSearch').click();
  await page.locator('#sidebar').waitFor({state:'visible'});
  await page.waitForFunction(()=>document.activeElement===document.getElementById('searchInput'),null,{timeout:5000});
  assert.equal(await page.locator('#searchInput').evaluate(n=>n===document.activeElement),true);
  await page.keyboard.type('focus probe');
  assert.equal(await page.locator('#searchInput').inputValue(),'focus probe');
  await page.locator('#searchInput').fill('');
  await page.keyboard.press('Escape');
  await page.locator('#sidebar').waitFor({state:'hidden'});
  await page.locator('#prompt').fill(source);
  await page.locator('#sendBtn').click();
  await page.locator('article.msg-ai .prose').last().getByText('Source-grounded summary', { exact: false }).waitFor();
  assert.match(await page.locator('article.msg-ai .prose').last().innerText(), /Source line/);
  await page.locator('article.msg-ai details').last().locator('summary').click();
  assert.match(await page.locator('article.msg-ai details').last().innerText(), /Model calls: 0/);

  await page.locator('#modelBtn').click();
  await page.getByRole('menuitemradio', { name: /Professional Reports/ }).click();
  await page.locator('#prompt').fill(source);
  await page.locator('#sendBtn').click();
  await page.locator('article.msg-ai .prose').last().getByText('Executive summary', { exact: false }).waitFor();
  assert.match(await page.locator('article.msg-ai .prose').last().innerText(), /Scope and limitations/);
  await page.locator('#liveWorkspace .ws-reading').getByText('Executive summary',{exact:true}).waitFor();
  await snapshot('02-dark-document-split');
  await page.locator('#liveWorkspace').getByRole('button',{name:'Exact text'}).click();
  assert.match(await page.locator('#liveWorkspace pre').innerText(), /# Evidence-based report/);
  await page.locator('#liveWorkspace').getByRole('button',{name:'Reading view'}).click();
  await page.locator('#liveWorkspace').getByRole('button',{name:'Expand',exact:true}).click();
  assert.equal(await page.locator('#main').evaluate(n=>n.inert),true);
  await page.keyboard.press('Escape');
  await page.locator('#liveWorkspace').waitFor({state:'hidden'});
  assert.equal(await page.locator('#main').evaluate(n=>n.inert),false);

  await page.locator('#modelBtn').click();
  await page.getByRole('menuitemradio', { name: /Smart Research/ }).click();
  await page.locator('#prompt').fill('What changed in inflation this month?');
  await page.locator('#sendBtn').click();
  await page.locator('article.msg-ai .prose').last().getByText('retrieved evidence', { exact: false }).waitFor();
  assert.match(await page.locator('article.msg-ai .prose').last().innerText(), /Economic release/);

  // A real research result must reach the workspace, not merely the chat.
  await page.locator('#liveWorkspace').waitFor({state:'visible'});
  assert.match(await page.locator('#liveWorkspace').innerText(), /Economic release/);
  await page.locator('#liveWorkspace .ws-geometry').waitFor({state:'visible'});
  await page.locator('.ws-activity summary').click();
  assert.match(await page.locator('.ws-activity').innerText(),/Requesting general search/);
  assert.match(await page.locator('.ws-activity').innerText(),/Source filtering complete · 2 sources/);
  assert.match(await page.locator('#liveWorkspace .ws-overview-rows').innerText(),/Not independently verified/);
  assert.equal(await page.locator('#liveWorkspace').getByRole('button',{name:'Data',exact:true}).isDisabled(),true);
  await snapshot('03-dark-research-sources');
  await page.locator('.ws-compare summary').click();
  assert.equal(await page.locator('.ws-compare-grid .ws-card').count(),2);
  assert.match(await page.locator('.ws-comparison-result').innerText(),/unique-term overlap/);
  assert.match(await page.locator('.ws-comparison-result').innerText(),/not agreement/);
  await page.getByLabel('Second source',{exact:true}).selectOption('0');
  assert.match(await page.locator('.ws-comparison-result').innerText(),/Choose two different sources/);
  await page.getByLabel('Second source',{exact:true}).selectOption('1');
  const downloaded=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download evidence JSON'}).click();
  const evidenceDownload=await downloaded;
  const evidenceData=JSON.parse(await readFile(await evidenceDownload.path(),'utf8'));
  assert.equal(evidenceData.sourceCount,2);
  assert.deepEqual(evidenceData.distinctHosts,['example.net','example.org']);
  assert.equal(evidenceData.verification,'not_independently_verified');
  assert.equal(evidenceData.sources[0].excerpt,'The example index changed from 2.1% to 2.3% in the reporting period.');
  await snapshot('08-evidence-comparison');
  await page.locator('.ws-compare summary').click();
  await page.locator('#liveWorkspace').getByRole('button',{name:'Preview source'}).first().click();
  assert.match(await page.locator('#liveWorkspace').innerText(), /NOT A LIVE EMBED/);
  assert.equal(await page.locator('#liveWorkspace').getByRole('link',{name:'Open original website'}).getAttribute('href'), 'https://example.org/economy');
  await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  await page.locator('#liveWorkspace').waitFor({state:'hidden'});
  // Native browser UI shell: real navigation and source view, no remote renderer claims.
  await page.locator('#railWeb').click();
  await page.locator('.nb-shell').waitFor({state:'visible'});
  assert.equal(await page.locator('#main').isHidden(),true);
  assert.equal(await page.locator('#navRail').isVisible(),true);
  assert.equal(await page.locator('.nb-page h2').innerText(),'Economic release');
  assert.match(await page.locator('.nb-status').innerText(),/Native rendering engine not connected/);
  await snapshot('07-native-browser-intelligence');
  await page.getByRole('button',{name:'New browser tab'}).click();
  assert.equal(await page.locator('.nb-tab').count(),2);
  const address=page.getByRole('textbox',{name:'Website address'});
  await address.fill('example.org/economy');
  await address.press('Enter');
  assert.equal(await page.locator('.nb-page h2').innerText(),'Economic release');
  await page.getByRole('button',{name:'Back',exact:true}).click();
  assert.equal(await page.locator('.nb-page h2').innerText(),'Explore a source');
  await page.getByRole('button',{name:'Forward',exact:true}).click();
  assert.equal(await page.locator('.nb-page h2').innerText(),'Economic release');
  await page.getByRole('button',{name:'Bookmark address'}).click();
  assert.equal(await page.getByRole('button',{name:'Bookmark address'}).getAttribute('aria-pressed'),'true');
  await address.fill('javascript:alert(1)');
  await address.press('Enter');
  assert.equal(await address.getAttribute('aria-invalid'),'true');
  await address.fill('https://example.net/unknown');
  await address.press('Enter');
  assert.match(await page.locator('.nb-page').innerText(),/Native webpage rendering is not available/);
  assert.equal(await page.locator('#liveWorkspace iframe').count(),0);
  await page.getByRole('button',{name:'Close tab 2'}).click();
  for(const view of ['Browser','Research','Intelligence']){
    await page.getByRole('button',{name:view,exact:true}).click();
    assert.equal(await page.getByRole('button',{name:view,exact:true}).getAttribute('aria-pressed'),'true');
    assert.equal(await page.locator('.nb-intelligence').isVisible(),view!=='Browser');
  }
  assert.equal(await page.getByRole('button',{name:'Extract full page'}).isDisabled(),true);
  await page.getByRole('button',{name:'Return to conversation'}).click();
  assert.equal(await page.locator('#main').isVisible(),true);
  await page.locator('#documentFileInput').setInputFiles({ name: 'meeting-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(source) });
  // setInputFiles dispatches change; it does not await the async File.text() handler.
  await page.waitForFunction(expected => document.getElementById('prompt').value === expected, source, { timeout: 10000 });
  assert.equal(await page.locator('#prompt').inputValue(), source);
  assert.deepEqual(modelRequests, [], 'V1 must not download or request model weights');
  await page.reload({ waitUntil: 'domcontentloaded' });
  await page.locator('article.msg-ai').last().waitFor();
  assert.equal(await page.locator('article.msg-ai').count(), 3, 'history should persist after reload');
  await page.locator('#workspaceToggle').click();
  assert.match(await page.locator('#liveWorkspace').innerText(), /Economic release/);
  await page.locator('#liveWorkspace').getByRole('checkbox',{name:'Auto-open'}).uncheck();
  await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  await page.locator('#railNew').click();
  await page.locator('#workspaceToggle').click();
  assert.doesNotMatch(await page.locator('#liveWorkspace').innerText(), /Economic release/);
  await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  await page.locator('#modelBtn').click();
  await page.getByRole('menuitemradio',{name:/Perfect Summaries/}).click();
  await page.locator('#prompt').fill(source);
  await page.locator('#sendBtn').click();
  await page.locator('article.msg-ai .prose').last().getByText('Source-grounded summary',{exact:false}).waitFor();
  assert.equal(await page.locator('#liveWorkspace').isHidden(),true,'manual auto-open override');
  // Real pointer clicks: no force, no disabled actionability checks.
  for(const width of [320,360,390,430,768,899]){
    await page.setViewportSize({width,height:844});
    const controls=await page.locator('.topbar button:visible, #workspaceToggle').evaluateAll(nodes=>nodes.filter(n=>n.id!=='expandBtn').map(n=>({id:n.id,x:n.getBoundingClientRect().left,right:n.getBoundingClientRect().right})));
    for(const c of controls)assert.ok(c.x>=-1&&c.right<=width+1,'header control outside viewport: '+c.id+' at '+width);
    const model=controls.find(c=>c.id==='modelBtn'),ws=controls.find(c=>c.id==='workspaceToggle');
    const overlap=await page.evaluate(()=>{const a=document.getElementById('modelBtn').getBoundingClientRect(),b=document.getElementById('workspaceToggle').getBoundingClientRect();return a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top});
    assert.equal(overlap,false,'model overlaps workspace at '+width);
    await page.locator('#workspaceToggle').click();
    await page.locator('#liveWorkspace').waitFor({state:'visible'});
    assert.equal(await page.locator('#liveWorkspace').getAttribute('aria-modal'),'true');
    assert.equal(await page.locator('#main').evaluate(n=>n.inert),true);
    const rect=await page.locator('#liveWorkspace').boundingBox();
    assert.ok(rect.x>=0&&rect.x+rect.width<=width+1,'mobile workspace fits viewport at '+width);
    if(width===390||width===320)await snapshot('04-dark-mobile-'+width);
    await page.keyboard.press('Escape');
    await page.locator('#liveWorkspace').waitFor({state:'hidden'});
    assert.equal(await page.locator('#main').evaluate(n=>n.inert),false);
    assert.equal(await page.locator('#workspaceToggle').evaluate(n=>document.activeElement===n),true);
  }
  for(const width of [1101,1280,1440]){
    await page.setViewportSize({width,height:844});
    await page.locator('#workspaceToggle').click();
    await page.locator('#liveWorkspace').waitFor({state:'visible'});
    const slider=page.locator('#liveWorkspace input[type=range]');
    await slider.fill('58');
    const mainRect=await page.locator('#main').boundingBox();
    assert.ok(mainRect.width>=360,'conversation remains usable at '+width);
    await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  }
  await page.setViewportSize({width:1280,height:820});
  await page.locator('#railHistory').click();
  await page.locator('[data-theme-set="light"]').click();
  await page.locator('#collapseBtn').click();
  assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
  await page.locator('#workspaceToggle').click();
  await snapshot('05-light-document-split');
  await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  console.log('WS-CP003.1 responsive controls: PASS (6 mobile widths, 3 desktop widths, real clicks, focus and split bounds)');
  console.log('browser deterministic V1 smoke: PASS (summary, report, research honesty, import, no model requests, persisted history)');
} catch(error) {
  if(receiptDir) {
    try { await snapshot('failure-state'); } catch {}
    await writeFile(join(receiptDir,'failure.txt'),String(error.stack||error)).catch(()=>{});
  }
  throw error;
} finally {
  await browser.close();
}
