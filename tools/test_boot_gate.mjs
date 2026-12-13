import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { existsSync } from 'node:fs';

const origin=process.env.SEREN_V1_TEST_URL||'http://127.0.0.1:8799/';
const browser=await chromium.launch({headless:true,executablePath:existsSync('/usr/bin/chromium')?'/usr/bin/chromium':chromium.executablePath()});
let count=0;
function check(name,predicate){assert.ok(predicate,name);count++;console.log('PASS',name);}
async function pageWithBoot(mode){
  const ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1280,height:820}});
  const page=await ctx.newPage();
  await page.route('**/js/store.mjs',async route=>{
    const response=await route.fetch();
    const original=await response.text();
    const anchor='export async function init() { const d = await db(); return d; }';
    assert.ok(original.includes(anchor),'exact store hook');
    const prefix=mode==='failure'?"window.__bootGateEntered=true; throw new Error('controlled boot failure');":"await new Promise(resolve=>{window.__releaseBootGate=resolve;window.__bootGateEntered=true;});";
    await route.fulfill({response,body:original.replace(anchor,'export async function init() { '+prefix+' const d = await db(); return d; }')});
  });
  await page.goto(origin,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__bootGateEntered===true);
  return {ctx,page};
}
try{
  const {ctx,page}=await pageWithBoot('delay');
  const rail=page.locator('#railWeb');
  check('delayed boot disables browser before handler',await rail.isDisabled()&&await rail.getAttribute('aria-busy')==='true');
  await rail.evaluate(el=>el.click());
  check('disabled browser cannot consume early click',await page.locator('.nb-shell').count()===0);
  await page.evaluate(()=>window.__releaseBootGate());
  await page.waitForFunction(()=>{const b=document.querySelector('#railWeb');return !b.disabled&&typeof b.onclick==='function'});
  check('ready state clears busy marker',await rail.getAttribute('aria-busy')===null);
  await rail.click();await page.locator('.nb-shell').waitFor();
  check('first ready click opens actual browser',await page.getByRole('textbox',{name:'Website address'}).isVisible());
  await page.getByRole('button',{name:'Return to conversation'}).click();
  check('return to chat still works',await page.locator('#main').isVisible());
  await ctx.close();
  const failed=await pageWithBoot('failure');
  await failed.page.waitForFunction(()=>document.querySelector('#railWeb').title.includes('Reload'));
  check('failed initialization leaves browser unavailable with error',await failed.page.locator('#railWeb').isDisabled()&&(await failed.page.locator('#footnote').innerText()).includes('controlled boot failure'));
  await failed.ctx.close();
  const normal=await browser.newContext({serviceWorkers:'block'});
  const normalPage=await normal.newPage();
  await normalPage.goto(origin,{waitUntil:'domcontentloaded'});
  await normalPage.locator('#railWeb').click();
  await normalPage.locator('.nb-shell').waitFor();
  check('ordinary first click opens browser without waiting logic',await normalPage.getByRole('textbox',{name:'Website address'}).isVisible());
  await normal.close();
}finally{await browser.close()}
console.log('BOOT_GATE_TOTAL',count);
