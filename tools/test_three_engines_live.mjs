import { chromium } from 'playwright';
import { mkdir,writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
const origin='https://seren7-native-browser-pilot-br7n.onrender.com';
const fixture=origin+'/phase01-fixture.html',out='three-engine-live-receipts';
await mkdir(out,{recursive:true});
const rows=[],traffic=[];
function record(name,pass,detail={}){rows.push({name,status:pass?'PASS':'FAIL',detail});console.log('ENGINE_LIVE '+JSON.stringify(rows.at(-1)));}
function check(name,pass,detail={}){record(name,!!pass,detail);if(!pass)throw Error(name);}
const browser=await chromium.launch({headless:true});
const query='James Webb Space Telescope';
let context,page;
async function fresh(){
  context=await browser.newContext({serviceWorkers:'block',viewport:{width:1440,height:1000}});
  page=await context.newPage();page.setDefaultTimeout(45000);
  page.on('request',r=>{const u=new URL(r.url());if(u.origin===origin&&u.pathname.startsWith('/api/')||u.hostname==='en.wikipedia.org'&&u.pathname==='/w/api.php')traffic.push({host:u.hostname,path:u.pathname,method:r.method()});});
  await page.goto(origin,{waitUntil:'domcontentloaded',timeout:90000});
  await page.locator('#railWeb').click({timeout:60000});await page.locator('.nb-shell').waitFor();
}
async function close(){
  if(context){try{await context.request.post(origin+'/api/browser/end',{headers:{Origin:origin},timeout:10000});}catch{}await context.close();context=null;}
}
async function settle(){await page.waitForFunction(()=>!document.querySelector('.nb-status').textContent.includes('Working in browser'),null,{timeout:42000});return await page.locator('.nb-status').innerText();}
async function operation(path,action){
  const start=performance.now();
  const [response]=await Promise.all([page.waitForResponse(r=>r.url()===origin+path&&r.request().method()==='POST',{timeout:45000}),action()]);
  const d=await response.json(),status=await settle();
  return {response,d,status,ms:Math.round(performance.now()-start)};
}
let wikiURL=null;
try{
  await fresh();
  const module=await context.request.get(origin+'/js/engine-router.mjs');
  const bytes=await module.body(),sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  check('exact deployed engine router',module.ok()&&sha==='56be6f6cdebe64b5be73e28d4c604184152ebb41',{sha});
  const configured=await context.request.get(origin+'/api/research?q=readiness');
  check('general search endpoint exists with explicit unconfigured status',configured.status()===503&&(await configured.json()).error==='general_search_not_configured',{status:configured.status()});
  const begin=performance.now();
  await page.getByRole('textbox',{name:'Website address'}).fill(query);
  await page.getByRole('button',{name:'Go',exact:true}).click();
  const panel=page.locator('.nb-search-recovery');
  await page.getByText('Wikipedia encyclopedic sources only',{exact:true}).waitFor({timeout:25000});
  const count=await panel.getByRole('button',{name:'Read source in Seren7'}).count();
  check('actual provider search without starting Browse',count>0&&traffic.some(t=>t.host==='en.wikipedia.org'&&t.path==='/w/api.php')&&!traffic.some(t=>t.path==='/api/browser/interactive'),{sourceCount:count,ms:Math.round(performance.now()-begin)});
  check('Search does not allocate browser cookie',!(await context.cookies()).some(c=>c.name==='__Host-seren-browser'));
  check('provider and limitations accurately labelled',(await panel.innerText()).includes('Wikipedia encyclopedic sources only')&&(await panel.innerText()).includes('James Webb Space Telescope'));
  await page.screenshot({path:out+'/01-search.png'});
  const card=panel.locator('article').filter({has:page.getByRole('heading',{name:query,exact:true})}).first();
  const f=await operation('/api/browser/fetch',()=>card.getByRole('button',{name:'Read source in Seren7'}).click());
  wikiURL=f.d.url||null;
  record('actual article Fetch HTTP and evidence',f.response.ok()&&f.d.httpStatus===200&&f.d.engine==='fetch'&&/James Webb Space Telescope/i.test(f.d.title||'')&&(f.d.text||'').length>1000,{apiStatus:f.response.status(),httpStatus:f.d.httpStatus,error:f.d.error,title:f.d.title,textLength:f.d.text?.length,ms:f.ms,status:f.status});
  check('Fetch source read without Browser session',f.response.ok()&&f.d.engine==='fetch'&&!traffic.some(t=>t.path==='/api/browser/interactive')&&!(await context.cookies()).some(c=>c.name==='__Host-seren-browser')&&await page.locator('.nb-live-frame').count()===0);
  check('Intelligent lens actual fetched evidence',await page.locator('.nb-read-text').isVisible()&&(await page.locator('.nb-intelligence').innerText()).includes('Source-grounded summary')&&f.d.text.includes('James Webb Space Telescope'));
  await page.screenshot({path:out+'/02-fetched.png'});
  const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Export page evidence'}).click()]);
  const json=JSON.parse(await (await import('node:fs/promises')).readFile(await download.path(),'utf8'));
  check('export identifies Fetch and source, no graphical frame',json.engine==='fetch'&&json.url===f.d.url&&json.text===f.d.text&&!!json.summary&&!json.jpeg);
}catch(e){record('search and fetch journey completed',false,{error:String(e).slice(0,400)});try{await page?.screenshot({path:out+'/search-fetch-failure.png'});}catch{}}
finally{await close();}
try{
  await fresh();
  const begin=traffic.length;
  await page.getByRole('textbox',{name:'Website address'}).fill(fixture);
  const b=await operation('/api/browser/interactive',()=>page.getByRole('button',{name:'Go',exact:true}).click());
  check('explicit URL Browse actual HTTP 200',b.response.ok()&&b.d.httpStatus===200&&await page.locator('.nb-live-frame').isVisible()&&!traffic.slice(begin).some(t=>t.path==='/api/browser/fetch'),{ms:b.ms,status:b.status});
  await page.getByRole('button',{name:'Original',exact:true}).click();
  const img=page.locator('.nb-live-frame');await img.scrollIntoViewIfNeeded();await page.waitForFunction(()=>document.querySelector('.nb-live-frame')?.naturalWidth===960);
  const box=await img.boundingBox();
  const c=await operation('/api/browser/interactive',()=>img.click({position:{x:1+110*(box.width-2)/960,y:1+120*(box.height-2)/640}}));
  check('Browse actual publisher DOM interaction',c.response.ok()&&c.d.text.includes('Real interaction passed'));
  await page.screenshot({path:out+'/03-browse.png'});
  const independent=await browser.newContext();
  try{
    const r=await independent.request.post(origin+'/api/browser/fetch',{headers:{Origin:origin},data:{url:fixture}});
    const d=await r.json();check('Fetch independent of occupied Browse session',r.ok()&&d.engine==='fetch'&&d.text.includes('Seren7 interactive browser test page')&&!(await independent.cookies()).some(c=>c.name==='__Host-seren-browser'),{apiStatus:r.status(),ms:d.elapsedMs});
  }finally{await independent.close();}
  // A real public article Original is a separate compatibility gate, not proof of Fetch.
  if(wikiURL){
    await page.getByRole('textbox',{name:'Website address'}).fill(wikiURL);
    const w=await operation('/api/browser/interactive',()=>page.getByRole('button',{name:'Go',exact:true}).click());
    record('actual article interactive Browse compatibility',w.response.ok()&&w.d.httpStatus===200&&/James Webb Space Telescope/i.test(w.d.title||''),{apiStatus:w.response.status(),httpStatus:w.d.httpStatus,error:w.d.error,ms:w.ms,status:w.status});
    await page.screenshot({path:out+'/04-article-original.png'});
  }
}catch(e){record('Browse journey completed',false,{error:String(e).slice(0,400)});try{await page?.screenshot({path:out+'/browse-failure.png'});}catch{}}
finally{await close();await browser.close();await writeFile(out+'/receipt.json',JSON.stringify({targetCommit:'47d9e6eba89936bf04eac7a11e1d7d39f129e718',tests:rows,traffic,wikiURL},null,2));}
console.log('THREE_ENGINE_TOTAL '+JSON.stringify({passed:rows.filter(x=>x.status==='PASS').length,failed:rows.filter(x=>x.status==='FAIL').length}));
if(rows.some(x=>x.status==='FAIL'))process.exitCode=1;
