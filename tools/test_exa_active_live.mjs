import {chromium} from 'playwright';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const origin='https://seren7-native-browser-pilot-br7n.onrender.com';
const out='exa-live-receipts',query='James Webb Space Telescope NASA mission science';
const rows=[],traffic=[]; await mkdir(out,{recursive:true});
function check(name,pass,detail={}){rows.push({name,status:pass?'PASS':'FAIL',detail});console.log('EXA_LIVE '+JSON.stringify(rows.at(-1)));if(!pass)throw Error(name);}
const browser=await chromium.launch(); const ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1440,height:1000}}); const page=await ctx.newPage();
page.setDefaultTimeout(45000);
page.on('request',r=>{const u=new URL(r.url());if(u.origin===origin&&u.pathname.startsWith('/api/')||u.hostname==='api.exa.ai'||u.hostname==='en.wikipedia.org')traffic.push({host:u.hostname,path:u.pathname,method:r.method()});});
async function api(path,action){
 const start=performance.now();
 const [response]=await Promise.all([page.waitForResponse(r=>r.url().startsWith(origin+path),{timeout:45000}),action()]);
 const d=await response.json();return {response,d,ms:Math.round(performance.now()-start)};
}
async function settle(){await page.waitForFunction(()=>!document.querySelector('.nb-status').textContent.includes('Working in browser'),null,{timeout:42000});}
try{
 await page.goto(origin,{waitUntil:'domcontentloaded',timeout:90000});
 for(const [file,expected] of [['web-research.mjs','f48602da896c3b730d8c7439ec9215e0a93ffd28'],['search-recovery.mjs','1a5833715c339c672e37f1f00e49c52fcbdf2aec']]){
  const r=await ctx.request.get(origin+'/js/'+file),b=await r.body();
  const sha=createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
  check('exact deployed '+file,r.ok()&&sha===expected,{sha});
 }
 await page.locator('#railWeb').click({timeout:60000});await page.locator('.nb-shell').waitFor();
 await page.getByRole('textbox',{name:'Website address'}).fill(query);
 const s=await api('/api/research?',()=>page.getByRole('button',{name:'Go',exact:true}).click());
 check('actual Exa provider response',s.response.ok()&&s.d.provider==='Exa Search'&&s.d.results?.length>0,{status:s.response.status(),provider:s.d.provider,error:s.d.error,count:s.d.results?.length,ms:s.ms,cached:s.d.cached});
 check('bounded valid source highlights',s.d.results.length<=8&&s.d.results.every(x=>typeof x.title==='string'&&x.title&&x.url.startsWith('https://')&&x.excerpt&&x.excerpt.length<=1100),{titles:s.d.results.map(x=>x.title),hosts:[...new Set(s.d.results.map(x=>new URL(x.url).hostname))]});
 check('actual general-web coverage',s.d.results.some(x=>!new URL(x.url).hostname.endsWith('wikipedia.org')));
 const panel=page.locator('.nb-search-recovery');
 await panel.getByRole('button',{name:'Read source in Seren7'}).first().waitFor();
 check('UI displays Exa results',await panel.getByText('Exa Search',{exact:true}).count()===s.d.results.length);
 check('no browser session or client credential request',!(await ctx.cookies()).some(x=>x.name==='__Host-seren-browser')&&!traffic.some(x=>x.host==='api.exa.ai'||x.path==='/api/browser/interactive'));
 await page.screenshot({path:out+'/01-exa-search.png'});
 const cacheStart=performance.now(),cr=await ctx.request.get(origin+'/api/research?q='+encodeURIComponent(query)),cd=await cr.json();
 check('repeat query returns same cached evidence',cr.ok()&&cd.cached===true&&JSON.stringify(cd.results)===JSON.stringify(s.d.results),{ms:Math.round(performance.now()-cacheStart)});
 // Select a genuine returned article; not a hardcoded replacement.
 const source=s.d.results.find(x=>new URL(x.url).hostname==='science.nasa.gov')||s.d.results.find(x=>new URL(x.url).hostname==='en.wikipedia.org')||s.d.results[0];
 const card=panel.locator('article').filter({has:page.getByRole('heading',{name:source.title,exact:true})}).first();
 const f=await api('/api/browser/fetch',()=>card.getByRole('button',{name:'Read source in Seren7'}).click());await settle();
 check('actual Exa result fetched independently',f.response.ok()&&f.d.engine==='fetch'&&f.d.httpStatus===200&&f.d.requestedUrl===source.url&&(f.d.text||'').length>100,{status:f.response.status(),error:f.d.error,url:source.url,finalUrl:f.d.url,title:f.d.title,textLength:f.d.text?.length,ms:f.ms});
 check('fetched text and grounded summary visible',await page.locator('.nb-read-text').isVisible()&&(await page.locator('.nb-intelligence').innerText()).includes('Source-grounded summary'));
 await page.screenshot({path:out+'/02-exa-source.png'});
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Export page evidence'}).click()]);
 const evidence=JSON.parse(await readFile(await download.path(),'utf8'));
 check('export retains original retrieved evidence',evidence.engine==='fetch'&&evidence.url===f.d.url&&evidence.text===f.d.text&&!!evidence.summary);
 const fixture=origin+'/phase01-fixture.html';
 await page.getByRole('textbox',{name:'Website address'}).fill(fixture);
 const b=await api('/api/browser/interactive',()=>page.getByRole('button',{name:'Go',exact:true}).click());await settle();
 check('Browse independent and working',b.response.ok()&&b.d.httpStatus===200&&await page.locator('.nb-live-frame').isVisible(),{ms:b.ms,error:b.d.error});
 await page.screenshot({path:out+'/03-browse.png'});
 // Additional, distinct query checks general web retrieval, not cached repeats.
 await page.getByRole('textbox',{name:'Website address'}).fill('Python SQLite FTS5 BM25 official documentation');
 const s2=await api('/api/research?',()=>page.getByRole('button',{name:'Go',exact:true}).click());
 check('second subject live Exa search',s2.response.ok()&&s2.d.provider==='Exa Search'&&s2.d.cached===false&&s2.d.results?.length>0,{ms:s2.ms,count:s2.d.results?.length,error:s2.d.error,hosts:s2.d.results?.map(x=>new URL(x.url).hostname)});
 await page.locator('.nb-search-recovery').getByRole('button',{name:'Read source in Seren7'}).first().waitFor();
 await page.screenshot({path:out+'/04-second-search.png'});
}catch(e){console.log('EXA_LIVE_ERROR '+String(e).slice(0,400));if(!rows.some(x=>x.status==='FAIL'))rows.push({name:'journey',status:'FAIL',detail:{error:String(e).slice(0,400)}});try{await page.screenshot({path:out+'/failure.png'});}catch{}}
finally{try{await ctx.request.post(origin+'/api/browser/end',{headers:{Origin:origin},timeout:10000});}catch{}await browser.close();await writeFile(out+'/receipt.json',JSON.stringify({targetCommit:'b974baad2729a9463caba27f51dfa3a5322a2ee7',rows,traffic},null,2));}
console.log('EXA_LIVE_TOTAL '+JSON.stringify({passed:rows.filter(x=>x.status==='PASS').length,failed:rows.filter(x=>x.status==='FAIL').length}));
if(rows.some(x=>x.status==='FAIL'))process.exitCode=1;
