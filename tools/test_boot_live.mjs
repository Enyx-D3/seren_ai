import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
const origin='https://seren7-native-browser-pilot-br7n.onrender.com/';
const out='boot-live-receipts';await mkdir(out,{recursive:true});
const checks=[];function check(name,condition){assert.ok(condition,name);checks.push(name);console.log('PASS',name);}
const browser=await chromium.launch({headless:true});
try{
  const ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1280,height:820}});
  try{
    const html=await ctx.request.get(origin);assert.equal(html.status(),200);
    const body=await html.text();
    check('deployed HTML includes disabled readiness gate',/id="railWeb"[^>]*disabled[^>]*aria-busy="true"/.test(body));
    const main=await ctx.request.get(origin+'js/main.mjs');assert.equal(main.status(),200);
    const bytes=await main.body();const sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
    check('deployed main module matches exact verified source',sha==='0c4f2d35eae9f7d6ccfde3c7ed7e80966f6b83e2');
    const page=await ctx.newPage();
    await page.goto(origin,{waitUntil:'domcontentloaded',timeout:90000});
    await page.locator('#railWeb').click({timeout:60000});
    await page.locator('.nb-shell').waitFor({timeout:15000});
    check('first ordinary click opens live browser',await page.getByRole('textbox',{name:'Website address'}).isVisible());
    await page.getByRole('textbox',{name:'Website address'}).fill(origin+'phase01-fixture.html');
    const responsePromise=page.waitForResponse(r=>r.url().endsWith('/api/browser/interactive')&&r.request().method()==='POST',{timeout:45000});
    await page.getByRole('button',{name:'Go',exact:true}).click();
    const response=await responsePromise;const data=await response.json();
    await page.waitForFunction(()=>document.querySelector('.nb-status')?.textContent.includes('HTTP 200'),{timeout:15000});
    check('real navigation works after first click',response.status()===200&&data.httpStatus===200&&await page.locator('.nb-live-frame').isVisible());
    check('no manual access key',await page.locator('.nb-shell input[type=password]').count()===0);
    await page.screenshot({path:out+'/live-browser.png'});
    const end=await ctx.request.post(origin+'api/browser/end',{headers:{Origin:origin.slice(0,-1)}});
    check('live session released',end.ok());
  }finally{await ctx.close();}
  for(let i=1;i<=5;i++){
    const ctx=await browser.newContext({serviceWorkers:'block'});
    try{
      const page=await ctx.newPage();await page.goto(origin,{waitUntil:'domcontentloaded',timeout:90000});
      await page.locator('#railWeb').click({timeout:60000});await page.locator('.nb-shell').waitFor({timeout:15000});
      check('fresh session first click '+i,await page.getByRole('textbox',{name:'Website address'}).isVisible());
    }finally{await ctx.close();}
  }
}finally{
  await browser.close();
  await writeFile(out+'/receipt.json',JSON.stringify({deployment:'34b2db0e8953775642a08d17f61cbb2536f76eb8',checks,scope:'actual hosted HTML, exact module bytes, ordinary UI clicks and one owned-page navigation'},null,2));
}
console.log('LIVE_BOOT_TOTAL',checks.length);
