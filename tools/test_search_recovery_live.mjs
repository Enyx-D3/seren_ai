import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { mkdir,writeFile } from 'node:fs/promises';
const origin='https://seren7-native-browser-pilot-br7n.onrender.com';
const query='James Webb Space Telescope';
const target='https://www.google.com/search?q='+encodeURIComponent(query);
const out='recovery-live-receipts';await mkdir(out,{recursive:true});
const checks=[],providers=[];let injected=0,actualNavigations=0,ctx;
function check(name,value){assert.ok(value,name);checks.push(name);console.log('PASS',name);}
const browser=await chromium.launch({headless:true});
try {
  ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1440,height:1000}});
  const page=await ctx.newPage();
  for(const [file,expected] of [['search-recovery.mjs','d84962885773a1e17d795b9c2307f87869e80b3c'],['native-browser.mjs','e08982cfc8ef32b8b413cacb6dd45679313e126a']]){
    const r=await ctx.request.get(origin+'/js/'+file);const bytes=await r.body();
    const sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
    check('deployed exact '+file,r.ok()&&sha===expected);
  }
  page.on('response',r=>{const u=new URL(r.url());if(u.pathname==='/api/research'||u.hostname==='en.wikipedia.org'&&u.pathname==='/w/api.php'){providers.push({host:u.hostname,path:u.pathname,status:r.status()});}});
  await page.route(origin+'/api/browser/interactive',async route=>{
    const d=route.request().postDataJSON();
    if(d.op==='navigate'&&d.url===target){injected++;return route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({error:'upstream_http_429'})});}
    actualNavigations++;return route.continue();
  });
  await page.goto(origin,{waitUntil:'domcontentloaded',timeout:90000});
  await page.locator('#railWeb').click({timeout:60000});
  await page.locator('.nb-shell').waitFor();
  await page.getByRole('textbox',{name:'Website address'}).fill(target);
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await page.locator('.nb-search-recovery').waitFor();
  check('controlled 429 displayed without false live page',injected===1&&/HTTP 429/.test(await page.locator('.nb-status').innerText())&&await page.locator('.nb-live-frame').count()===0);
  check('query preserved',await page.getByLabel('Alternative research query').inputValue()===query);
  check('no automatic search or retry',providers.length===0&&actualNavigations===0);
  await page.screenshot({path:out+'/01-refusal.png'});
  await page.getByRole('button',{name:'Search sources',exact:true}).click();
  await page.waitForFunction(()=>{const p=document.querySelector('.nb-search-recovery');return p&&!p.textContent.includes('Retrieving alternative sources')}, {timeout:30000});
  const panel=page.locator('.nb-search-recovery');
  const sourceCount=await panel.getByRole('button',{name:'Open source in Seren7'}).count();
  console.log('PROVIDER_RECEIPT '+JSON.stringify({providers,sourceCount,text:(await panel.innerText()).slice(0,600)}));
  await page.screenshot({path:out+'/02-recovery.png'});
  check('actual alternative provider returned sources',sourceCount>0&&providers.some(x=>x.status===200));
  check('correct attribution and no Google substitution',(await panel.innerText()).includes('not Google results')&&/Wikipedia|Brave Search/.test(await panel.innerText()));
  const first=panel.locator('article').first;
  check('actual relevant result',/James Webb|Webb Space Telescope/i.test(await panel.innerText()));
  const responsePromise=page.waitForResponse(r=>r.url()===origin+'/api/browser/interactive'&&r.request().method()==='POST',{timeout:45000});
  await first.getByRole('button',{name:'Open source in Seren7'}).click();
  const response=await responsePromise,d=await response.json();
  await page.waitForFunction(()=>!document.querySelector('.nb-status').textContent.includes('Working in browser'));
  console.log('SOURCE_OPEN '+JSON.stringify({status:response.status(),httpStatus:d.httpStatus,error:d.error,title:d.title,url:d.url}));
  check('real source opens internally',response.ok()&&d.httpStatus===200&&await page.locator('.nb-live-frame').isVisible()&&await panel.count()===0);
  check('Intelligent lens reads actual source',(await page.locator('.nb-intelligence').innerText()).includes('Source-grounded summary'));
  await page.screenshot({path:out+'/03-source.png'});
}finally{
  if(ctx){try{await ctx.request.post(origin+'/api/browser/end',{headers:{Origin:origin},timeout:10000});}catch{}await ctx.close();}
  await browser.close();
  await writeFile(out+'/receipt.json',JSON.stringify({commit:'a4c57a8579cf00fce90cea994e139db0b66bb8b0',checks,providers,injected,actualNavigations,scope:'Injected Google 429 in deployed UI; alternative provider and source opening are real. Native Google search not retested.'},null,2));
}
console.log('RECOVERY_LIVE_TOTAL',checks.length);
