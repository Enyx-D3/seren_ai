import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { chromium } from 'playwright';

const origin = process.env.SEREN_V1_TEST_URL || 'http://127.0.0.1:8799/';
const installedChrome = existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : chromium.executablePath();
const browser = await chromium.launch({ headless: true, executablePath: installedChrome, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 820 } });
await page.route('**/api/research?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({
  provider: 'Brave Search', results: [{ title: 'Economic release', url: 'https://example.org/economy',
    excerpt: 'The example index changed from 2.1% to 2.3% in the reporting period.' }, { title: 'Second source', url: 'https://example.org/second', excerpt: 'The second source offers a separate excerpt.' }],
}) }));
let frameRequests=0;
await page.route('https://example.org/economy',route=>{frameRequests++;return route.fulfill({contentType:'text/html',body:'<h1>Test webpage</h1><script>document.body.dataset.executed=1</script>'});});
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
  await page.locator('#liveWorkspace').getByRole('button',{name:'Compare',exact:true}).click();
  assert.equal(await page.locator('#liveWorkspace .ws-compare .ws-card').count(),2);
  await page.locator('#liveWorkspace').getByRole('button',{name:'Sources',exact:true}).click();
  assert.match(await page.locator('#liveWorkspace .ws-activity').innerText(), /Research activity/);
  await page.locator('#liveWorkspace').getByRole('button',{name:'Preview source'}).first().click();
  assert.match(await page.locator('#liveWorkspace').innerText(), /NOT A LIVE EMBED/);
  assert.equal(await page.locator('#liveWorkspace').getByRole('link',{name:'Open original website'}).getAttribute('href'), 'https://example.org/economy');
  assert.equal(frameRequests,0,'no source page request before consent');
  await page.getByRole('button',{name:'Load webpage preview'}).click();
  const frame=page.locator('#liveWorkspace iframe');
  assert.equal(await frame.getAttribute('sandbox'),'');
  assert.equal(await frame.getAttribute('referrerpolicy'),'no-referrer');
  await page.frameLocator('#liveWorkspace iframe').getByRole('heading',{name:'Test webpage'}).waitFor();
  assert.equal(frameRequests,1);
  assert.equal(await page.frameLocator('#liveWorkspace iframe').locator('body').getAttribute('data-executed'),null,'sandbox blocks source scripts');
  await page.getByRole('button',{name:'Close webpage preview'}).click();
  assert.equal(await frame.count(),0);
  await page.locator('#liveWorkspace').getByRole('button',{name:'Close',exact:true}).click();
  await page.locator('#liveWorkspace').waitFor({state:'hidden'});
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
  await page.locator('#newBtn').click();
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
    const controls=await page.locator('.topbar button:visible').evaluateAll(nodes=>nodes.filter(n=>n.id!=='expandBtn').map(n=>({id:n.id,x:n.getBoundingClientRect().left,right:n.getBoundingClientRect().right})));
    for(const c of controls)assert.ok(c.x>=-1&&c.right<=width+1,'header control outside viewport: '+c.id+' at '+width);
    const model=controls.find(c=>c.id==='modelBtn'),ws=controls.find(c=>c.id==='workspaceToggle');
    assert.ok(model.right<=ws.x+1,'model overlaps workspace at '+width);
    await page.locator('#workspaceToggle').click();
    await page.locator('#liveWorkspace').waitFor({state:'visible'});
    assert.equal(await page.locator('#liveWorkspace').getAttribute('aria-modal'),'true');
    assert.equal(await page.locator('#main').evaluate(n=>n.inert),true);
    const rect=await page.locator('#liveWorkspace').boundingBox();
    assert.ok(rect.x>=0&&rect.x+rect.width<=width+1,'mobile workspace fits viewport at '+width);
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
  console.log('WS-CP003.1 responsive controls: PASS (6 mobile widths, 3 desktop widths, real clicks, focus and split bounds)');
  console.log('browser deterministic V1 smoke: PASS (summary, report, research honesty, import, no model requests, persisted history)');
} finally {
  await browser.close();
}
