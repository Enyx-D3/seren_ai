// Existing source shell plus explicitly authorized read-only live capture pilot.
export function browserAddress(value) {
  const s=String(value??'').trim();
  if(!s||s.length>2048||/\s/.test(s))return null;
  try { const u=new URL(/^[a-z][a-z\d+.-]*:/i.test(s)?s:'https://'+s); return u.protocol==='https:'&&!u.username&&!u.password?u.href:null; } catch { return null; }
}
export function createNativeBrowser(doc,{close,orbit}) {
  let tabs=[],active=0,serial=0,view='intelligence',sources=[],saved=new Set(),error='',draft=null;
  const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
  let host=null, pilotKey='', pendingCapture=null;
  const allowed=new Set(['https://example.org/','https://example.com/']);
  const clearCapture=()=>{pendingCapture?.abort();pendingCapture=null;};
  async function captureLive(){
    const tab=current(),address=url();if(!allowed.has(address)||pendingCapture)return;if(pilotKey.length<32){error='Enter the pilot access key.';draw();return;}
    const controller=new AbortController();pendingCapture=controller;delete tab.capture;error='';draw();
    try{
      const response=await doc.defaultView.fetch('/api/browser/capture',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+pilotKey},body:JSON.stringify({url:address}),signal:controller.signal,cache:'no-store'});
      if(!response.ok)throw Error('Live capture failed (HTTP '+response.status+').');
      const data=await response.json();
      if(data.state!=='loaded'||data.url!==address||data.httpStatus!==200||typeof data.title!=='string'||typeof data.text!=='string'||typeof data.png!=='string'||data.png.length>2800000||!/^iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(data.png))throw Error('Invalid live capture receipt.');
      if(!controller.signal.aborted&&tabs.includes(tab)&&tab.history[tab.index]===address)tab.capture=data;
    }catch(e){if(!controller.signal.aborted)error=String(e.message||'Live capture failed.');}
    finally{if(pendingCapture===controller){pendingCapture=null;draw();}}
  }
  const add=()=>{if(tabs.length>=12)return;tabs.push({id:++serial,history:[''],index:0});active=tabs.length-1;error='';draft=null;};
  const current=()=>tabs[active];
  const url=()=>current()?.history[current().index]||'';
  const match=()=>sources.find(s=>s.url===url());
  const title=()=>match()?.title||(url()?new URL(url()).hostname:'New tab');
  function navigate(value){clearCapture();const next=browserAddress(value);if(!next){error='Enter a valid HTTPS address.';draft=String(value);draw('address');return;}const tab=current();if(next!==url()){tab.history=tab.history.slice(0,tab.index+1);tab.history.push(next);tab.index++;}draft=null;error='';draw('address');}
  function draw(focus){if(!host)return;const previous=host.contains(doc.activeElement)?doc.activeElement.dataset.nbKey:null;host.replaceChildren();host.className='nb-shell';if(!tabs.length)add();const currentUrl=url(),source=match(),live=current().capture?.url===currentUrl?current().capture:null;
    const button=(label,fn,key,disabled=false)=>{const b=el('button',label,'nb-btn');b.type='button';b.dataset.nbKey=key;b.disabled=disabled;b.onclick=fn;return b;};
    const external=(label,address)=>{const a=el('a',label,'nb-btn nb-link');a.href=address;a.target='_blank';a.rel='noopener noreferrer';return a;};
    const strip=el('div',null,'nb-tabs');const list=el('div',null,'nb-tablist');list.setAttribute('role','group');list.setAttribute('aria-label','Browser tabs');
    tabs.forEach((tab,i)=>{const address=tab.history[tab.index],sourceTitle=sources.find(s=>s.url===address)?.title;const wrap=el('div',null,'nb-tab');const b=button(sourceTitle||(address?new URL(address).hostname:'New tab'),()=>{clearCapture();active=i;error='';draft=null;draw('tab-'+tab.id);},'tab-'+tab.id);b.setAttribute('aria-pressed',String(i===active));const x=button('×',()=>{clearCapture();tabs.splice(i,1);active=Math.max(0,active-(i<active?1:0));active=Math.min(active,tabs.length-1);if(!tabs.length)add();error='';draft=null;draw('tab-'+current().id);},'close-'+tab.id);x.setAttribute('aria-label','Close tab '+(i+1));wrap.append(b,x);list.append(wrap);});
    strip.append(list,button('+',()=>{add();draw('address');},'new',tabs.length>=12),button('Chat',()=>{clearCapture();close();},'close'));strip.lastChild.setAttribute('aria-label','Return to conversation');strip.children[1].setAttribute('aria-label','New browser tab');
    const toolbar=el('form',null,'nb-toolbar');toolbar.setAttribute('aria-label','Browser address and navigation');const nav=el('div',null,'nb-nav');
    for(const [label,delta,key] of [['←',-1,'back'],['→',1,'forward']]){const b=button(label,()=>{clearCapture();current().index+=delta;error='';draft=null;draw(key);},key,current().index+delta<0||current().index+delta>=current().history.length);b.setAttribute('aria-label',key==='back'?'Back':'Forward');nav.append(b);}
    const refresh=button('↻',()=>{error='';draft=null;draw('refresh');},'refresh',!source);refresh.setAttribute('aria-label','Refresh local excerpt');refresh.title='Refreshes the stored excerpt only';nav.append(refresh);
    const input=el('input');input.type='text';input.inputMode='url';input.autocomplete='off';input.spellcheck=false;input.placeholder='Enter HTTPS address';input.value=draft??currentUrl;input.dataset.nbKey='address';input.setAttribute('aria-label','Website address');input.setAttribute('aria-invalid',String(!!error));input.oninput=()=>{draft=input.value;};
    const go=el('button','Go','nb-btn');go.type='submit';const bookmark=button(saved.has(currentUrl)?'★':'☆',()=>{if(saved.has(currentUrl))saved.delete(currentUrl);else saved.add(currentUrl);draw('bookmark');},'bookmark',!currentUrl);bookmark.setAttribute('aria-label','Bookmark address');bookmark.setAttribute('aria-pressed',String(saved.has(currentUrl)));
    toolbar.append(nav,input,go,bookmark);toolbar.onsubmit=e=>{e.preventDefault();navigate(input.value);};
    const modes=el('div',null,'nb-modes');modes.setAttribute('role','group');modes.setAttribute('aria-label','Browser viewing modes');for(const [id,label] of [['browser','Browser'],['intelligence','Intelligence'],['research','Research']]){const b=button(label,()=>{view=id;draw('view-'+id);},'view-'+id);b.setAttribute('aria-pressed',String(view===id));modes.append(b);}
    const status=el('p',error||(pendingCapture?'Requesting live document capture…':live?'Live document capture · HTTP '+live.httpStatus:'Source preview · Live pilot requires an access key'),'nb-status');status.setAttribute('role','status');
    const body=el('div',null,'nb-body nb-view-'+view);const page=el('article',null,'nb-page');page.append(el('small',source?'RETRIEVED SOURCE EXCERPT':'SEREN7 BROWSER','nb-eyebrow'),el('h2',source?source.title:currentUrl?title():'Explore a source'));
    page.append(el('p',source?source.excerpt:currentUrl?'This address is not in the retrieved evidence. Native webpage rendering is not available in this web build.':'Choose a retrieved source or enter an HTTPS address. No websites are loaded automatically.'));
    if(source)page.append(el('p','Provider: '+source.provider+' · Not independently verified','nb-muted'));if(currentUrl)page.append(external('Open original website ↗',currentUrl));
    const pilot=el('section',null,'nb-picks');pilot.append(el('h3','Live browser pilot'),el('p','Read-only HTTPS document capture. Supported addresses: example.org and example.com. No scripts, interactive browsing or subresources.','nb-muted'));
    const access=el('input');access.type='password';access.autocomplete='off';access.placeholder='Pilot access key';access.setAttribute('aria-label','Pilot access key');access.value=pilotKey;access.oninput=()=>{pilotKey=access.value;};
    pilot.append(access,button('Capture live page',()=>captureLive(),'live-capture',!allowed.has(currentUrl)||!!pendingCapture));
    if(pendingCapture)pilot.append(button('Stop capture',()=>{clearCapture();draw();},'stop-capture'));
    if(live){const img=el('img');img.src='data:image/png;base64,'+live.png;img.alt='Captured live document';img.style.maxWidth='100%';pilot.append(el('h3',live.title),img,el('p',live.text),el('p','Live DOM text · not independently verified','nb-muted'));}
    page.append(pilot);
    const picks=el('section',null,'nb-picks');picks.append(el('h3','Retrieved sources'));if(!sources.length)picks.append(el('p','No research sources in this conversation.'));for(const s of sources){const b=button(s.title,()=>navigate(s.url),'source-'+s.sourceIndex);picks.append(b);}page.append(picks);
    if(saved.size){const bookmarks=el('section',null,'nb-picks');bookmarks.append(el('h3','Session bookmarks'));for(const address of saved)bookmarks.append(button(new URL(address).hostname,()=>navigate(address),'saved-'+[...saved].indexOf(address)));page.append(bookmarks);}
    body.append(page);if(view!=='browser'){const side=el('aside',null,'nb-intelligence');side.append(el('h3',view==='research'?'Research evidence':'Intelligence'),orbit(),el('p',source?'Evidence available from the existing research result.':'Select a retrieved source to inspect its evidence.','nb-muted'));
      const evidence=el('div',null,'nb-evidence');for(const [label,value] of [['Source',source?source.title:'None selected'],['Provider',source?source.provider:'—'],['Verification',source?'Not independently verified':'Not available']]){const r=el('div',null,'nb-evidence-row');r.append(el('span',label),el('strong',value));evidence.append(r);}side.append(evidence);
      for(const label of ['Extract full page','Summarize webpage','Collect new evidence','Verify sources','Ask about this page']){const b=button(label,()=>{},'unavailable-'+label,true);b.title='Requires native rendering or engine integration';side.append(b);}side.append(el('p','Page-level intelligence requires a connected browser engine.','nb-muted'));body.append(side);}
    host.append(strip,toolbar,modes,status,body);const k=focus||previous;if(k)[...host.querySelectorAll('[data-nb-key]')].find(n=>n.dataset.nbKey===k&&!n.disabled)?.focus({preventScroll:true});
  }
  return {render(node,evidence){host=node;sources=evidence.filter(s=>s.url);if(!tabs.length){add();if(sources.length)current().history[0]=sources[0].url;}draw();},reset(){clearCapture();pilotKey='';tabs=[];active=0;view='intelligence';sources=[];saved.clear();error='';draft=null;host=null;}};
}
