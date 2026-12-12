import {produceDeterministicV1} from './deterministic-v1.mjs';

export function browserAddress(value) {
  const s=String(value??'').trim();
  if(!s||s.length>2048||/\s|\\/.test(s))return null;
  try {
    const u=new URL(/^[a-z][a-z\d+.-]*:/i.test(s)?s:'https://'+s);
    if(u.protocol!=='https:'||u.username||u.password||u.port||!u.hostname.includes('.')||u.hostname.endsWith('.')||!/[a-z]/.test(u.hostname.split('.').at(-1))||/\.(localhost|local|internal|test|invalid|onion|lan|corp|home\.arpa)$/.test(u.hostname))return null;
    u.hash='';return u.href;
  }catch{return null;}
}
export function createNativeBrowser(doc,{close,orbit}) {
  let tabs=[],active=0,serial=0,view='intelligence',sources=[],saved=new Set(),error='',draft=null;
  let host=null,pilotKey='',pending=null,voice=null;
  const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
  const current=()=>tabs[active];
  const entry=()=>current()?.history[current().index];
  const url=()=>entry()?.url||'';
  const live=()=>entry()?.capture||null;
  const match=()=>sources.find(s=>s.url===url());
  const title=()=>live()?.title||match()?.title||(url()?new URL(url()).hostname:'New tab');
  const cancel=()=>{if(pending){pending.controller.abort();pending=null;}};
  const add=()=>{if(tabs.length>=12)return;cancel();tabs.push({id:++serial,history:[{url:''}],index:0});active=tabs.length-1;error='';draft=null;};
  const statusText=code=>({400:'Enter a public HTTPS address.',401:'Access key rejected. Enter the Render pilot key.',403:'Open the Render-hosted Seren7 site to connect.',429:'Browser busy or rate limited. Retry shortly.',502:'Public HTML document unavailable (site restrictions or rendering failure).',504:'Capture timed out.'})[code]||'Browser request failed (HTTP '+code+').';
  async function capture(force=false){
    const e=entry(),requested=url();if(!e||!requested)return;
    if(!force&&e.capture){draw();return;}
    cancel();if(force){delete e.capture;delete e.summary;}if(pilotKey.length<32){error='Enter the pilot access key to load this page.';draw('access');return;}
    const controller=new AbortController(),job={controller,e};pending=job;error='';draw();
    const timer=doc.defaultView.setTimeout(()=>controller.abort(),40000);
    try{
      const response=await doc.defaultView.fetch('/api/browser/capture',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+pilotKey},body:JSON.stringify({url:requested}),signal:controller.signal,cache:'no-store'});
      if(!response.ok)throw Error(statusText(response.status));
      const data=await response.json(),final=browserAddress(data.url);
      if(data.state!=='loaded'||data.requestedUrl!==requested||final!==data.url||data.httpStatus!==200||typeof data.title!=='string'||typeof data.text!=='string'||data.text.length>100000||typeof data.png!=='string'||data.png.length>2800000||!/^iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(data.png)||!Array.isArray(data.links))throw Error('Invalid live document receipt.');
      if(pending===job&&!controller.signal.aborted&&entry()===e){
        const links=data.links.slice(0,60).filter(l=>l&&typeof l.title==='string'&&browserAddress(l.url)===l.url);
        for(const tab of tabs)for(const old of tab.history)if(old!==e){delete old.capture;delete old.summary;}
        e.url=final;e.capture={...data,links};e.summary=produceDeterministicV1('summary',data.text);draft=null;
      }
    }catch(err){if(pending===job)error=controller.signal.aborted?'Capture timed out.':String(err.message||'Live capture failed.');}
    finally{doc.defaultView.clearTimeout(timer);if(pending===job){pending=null;draw();}}
  }
  function navigate(value){cancel();const next=browserAddress(value);if(!next){error='Enter a valid public HTTPS address.';draft=String(value);draw('address');return;}
    const tab=current();if(next!==url()){tab.history=tab.history.slice(0,tab.index+1);tab.history.push({url:next});if(tab.history.length>30)tab.history.shift();tab.index=tab.history.length-1;}
    draft=null;error='';draw('address');if(pilotKey.length>=32)void capture();else{error='Enter the pilot access key to load this page.';draw('access');}}
  function move(delta){cancel();const t=current();if(t.index+delta<0||t.index+delta>=t.history.length)return;t.index+=delta;error='';draft=null;draw();if(url()&&pilotKey.length>=32)void capture();}
  function mode(id){view=id;draw('view-'+id);}
  function voiceCommand(text){const s=text.trim();switch(s.toLowerCase()){
    case 'back':move(-1);return;case 'forward':move(1);return;case 'refresh':case 'reload':void capture(true);return;case 'original':case 'browser':mode('browser');return;case 'intelligent':case 'intelligence':mode('intelligence');return;case 'research':mode('research');return;
  }const address=s.replace(/^(open|go to|navigate to)\s+/i,'').replace(/\s+dot\s+/gi,'.');navigate(address);}
  function startVoice(){const SR=doc.defaultView.SpeechRecognition||doc.defaultView.webkitSpeechRecognition;if(!SR)return;voice?.abort();const r=new SR();voice=r;r.lang='en-US';r.interimResults=false;r.maxAlternatives=1;r.onresult=e=>{if(voice===r)voiceCommand(e.results[0][0].transcript);};r.onerror=()=>{if(voice!==r)return;error='Voice recognition unavailable or microphone permission denied.';draw();};r.onend=()=>{if(voice===r)voice=null;};try{r.start();}catch{error='Could not start voice recognition.';draw();}}
  function draw(focus){if(!host)return;const previous=host.contains(doc.activeElement)?doc.activeElement.dataset.nbKey:null;host.replaceChildren();host.className='nb-shell';if(!tabs.length)add();const currentUrl=url(),source=match(),data=live();
    const button=(label,fn,key,disabled=false)=>{const b=el('button',label,'nb-btn');b.type='button';b.dataset.nbKey=key;b.disabled=disabled;b.onclick=fn;return b;};
    const external=(label,address)=>{const a=el('a',label,'nb-btn nb-link');a.href=address;a.target='_blank';a.rel='noopener noreferrer';return a;};
    const strip=el('div',null,'nb-tabs'),list=el('div',null,'nb-tablist');list.setAttribute('role','group');list.setAttribute('aria-label','Browser tabs');
    tabs.forEach((tab,i)=>{const e=tab.history[tab.index],wrap=el('div',null,'nb-tab');const b=button(e.capture?.title||sources.find(s=>s.url===e.url)?.title||(e.url?new URL(e.url).hostname:'New tab'),()=>{cancel();active=i;error='';draft=null;draw('tab-'+tab.id);if(url()&&pilotKey.length>=32)void capture();},'tab-'+tab.id);b.setAttribute('aria-pressed',String(i===active));const x=button('×',()=>{cancel();tabs.splice(i,1);active=Math.max(0,active-(i<active?1:0));active=Math.min(active,tabs.length-1);if(!tabs.length)add();error='';draft=null;draw();},'close-'+tab.id);x.setAttribute('aria-label','Close tab '+(i+1));wrap.append(b,x);list.append(wrap);});
    strip.append(list,button('+',()=>{add();draw('address');},'new',tabs.length>=12),button('Chat',()=>{cancel();voice?.abort();voice=null;close();},'close'));strip.lastChild.setAttribute('aria-label','Return to conversation');strip.children[1].setAttribute('aria-label','New browser tab');
    const toolbar=el('form',null,'nb-toolbar');toolbar.setAttribute('aria-label','Browser address and navigation');const nav=el('div',null,'nb-nav');
    for(const [label,delta,key] of [['←',-1,'back'],['→',1,'forward']]){const b=button(label,()=>move(delta),key,current().index+delta<0||current().index+delta>=current().history.length);b.setAttribute('aria-label',key==='back'?'Back':'Forward');nav.append(b);}
    const refresh=button('↻',()=>capture(true),'refresh',!currentUrl||!!pending);refresh.setAttribute('aria-label','Reload live document');nav.append(refresh);
    const input=el('input');input.type='text';input.inputMode='url';input.autocomplete='off';input.spellcheck=false;input.placeholder='Enter HTTPS address';input.value=draft??currentUrl;input.dataset.nbKey='address';input.setAttribute('aria-label','Website address');input.setAttribute('aria-invalid',String(error.includes('valid public HTTPS address')));input.oninput=()=>{draft=input.value;};
    const go=el('button','Go','nb-btn');go.type='submit';const bookmark=button(saved.has(currentUrl)?'★':'☆',()=>{if(saved.has(currentUrl))saved.delete(currentUrl);else saved.add(currentUrl);draw('bookmark');},'bookmark',!currentUrl);bookmark.setAttribute('aria-label','Bookmark address');bookmark.setAttribute('aria-pressed',String(saved.has(currentUrl)));
    toolbar.append(nav,input,go,bookmark);toolbar.onsubmit=e=>{e.preventDefault();navigate(input.value);};
    const modes=el('div',null,'nb-modes');modes.setAttribute('role','group');modes.setAttribute('aria-label','Browser viewing modes');for(const [id,label] of [['browser','Original'],['intelligence','Intelligent'],['research','Research']]){const b=button(label,()=>mode(id),'view-'+id);b.setAttribute('aria-pressed',String(view===id));modes.append(b);}
    if(doc.defaultView.SpeechRecognition||doc.defaultView.webkitSpeechRecognition){const mic=button('Voice',startVoice,'voice');mic.title='Uses your browser speech recognition; may send audio to its provider.';modes.append(mic);}
    if(pending)modes.append(button('Stop',()=>{cancel();error='Capture stopped on this device.';draw();},'stop'));
    const status=el('p',error||(pending?'Loading public document…':data?'Live document · HTTP '+data.httpStatus+' · '+Math.round(data.elapsedMs)+' ms':source?'Stored research excerpt':'Enter an HTTPS address to explore'),'nb-status');status.setAttribute('role','status');
    const body=el('div',null,'nb-body nb-view-'+view),page=el('article',null,'nb-page');page.append(el('small',data?'LIVE DOCUMENT':source?'RETRIEVED SOURCE EXCERPT':'SEREN7 BROWSER','nb-eyebrow'),el('h2',currentUrl?title():'Explore a source'));
    if(currentUrl)page.append(external('Open original website ↗',currentUrl));
    if(view==='browser')page.append(el('p','Original website opens in your own browser with publisher layout and controls. The in-app preview is read-only.','nb-muted'));
    if(data){const img=el('img');img.src='data:image/png;base64,'+data.png;img.alt='Rendered document preview';img.style.maxWidth='100%';if(view==='browser')page.append(img);
      const details=el('details');details.open=view!=='browser';details.append(el('summary','Rendered page text'),el('pre',data.text));details.lastChild.style.whiteSpace='pre-wrap';details.lastChild.style.overflowWrap='anywhere';page.append(details,el('p',data.scope,'nb-muted'));
      if(data.links.length){const links=el('section',null,'nb-picks');links.append(el('h3','Links on this page'));for(const l of data.links)links.append(button(l.title,()=>navigate(l.url),'link-'+links.children.length));page.append(links);}
    }else if(source)page.append(el('p',source.excerpt),el('p','Provider: '+source.provider+' · Not independently verified','nb-muted'));
    else page.append(el('p',currentUrl?'No live document captured for this address yet.':'Enter an HTTPS address or choose a retrieved source.'));
    const accessBox=el('section',null,'nb-picks');if(pilotKey.length<32||error.includes('key')){accessBox.append(el('h3','Connect browser session'));const access=el('input');access.type='password';access.autocomplete='off';access.placeholder='Pilot access key';access.dataset.nbKey='access';access.setAttribute('aria-label','Pilot access key');access.value=pilotKey;access.oninput=()=>{pilotKey=access.value;};accessBox.append(access,button('Connect and load',()=>capture(true),'connect',!currentUrl));}else accessBox.append(button('Disconnect browser session',()=>{cancel();pilotKey='';for(const tab of tabs)for(const e of tab.history){delete e.capture;delete e.summary;}error='';draw();},'disconnect'));page.append(accessBox);
    const picks=el('section',null,'nb-picks');picks.append(el('h3','Retrieved sources'));if(!sources.length)picks.append(el('p','No research sources in this conversation.'));for(const s of sources)picks.append(button(s.title,()=>navigate(s.url),'source-'+s.sourceIndex));page.append(picks);
    if(saved.size){const bookmarks=el('section',null,'nb-picks');bookmarks.append(el('h3','Session bookmarks'));for(const address of saved)bookmarks.append(button(new URL(address).hostname,()=>navigate(address),'saved-'+[...saved].indexOf(address)));page.append(bookmarks);}
    body.append(page);if(view!=='browser'){const side=el('aside',null,'nb-intelligence');side.append(el('h3',view==='research'?'Research evidence':'Intelligence'),orbit());
      const evidence=el('div',null,'nb-evidence');for(const [label,value] of [['Source',data?data.title:source?source.title:'None selected'],['Provider',data?'Live public document':source?source.provider:'—'],['Verification',data||source?'Not independently verified':'Not available']]){const r=el('div',null,'nb-evidence-row');r.append(el('span',label),el('strong',value));evidence.append(r);}side.append(evidence);
      if(data){const summary=entry().summary;side.append(el('h3','Source-grounded summary'));if(summary.evidence.length){for(const item of summary.evidence)side.append(el('p',item.text+' [Page text line '+item.line+']'));}else side.append(el('p',summary.text));side.append(el('p','Extractive summary, not independent fact-checking.','nb-muted'));
        side.append(button('Export page evidence',()=>{const {png,...receipt}=data;const blob=new Blob([JSON.stringify({...receipt,summary},null,2)],{type:'application/json'});const href=doc.defaultView.URL.createObjectURL(blob);const a=el('a');a.href=href;a.download='seren7-page-evidence.json';a.click();doc.defaultView.setTimeout(()=>doc.defaultView.URL.revokeObjectURL(href),1000);},'export'));
      }else side.append(el('p','Load a live document to extract and summarize its evidence.','nb-muted'));body.append(side);}
    host.append(strip,toolbar,modes,status,body);const k=focus||previous;if(k)[...host.querySelectorAll('[data-nb-key]')].find(n=>n.dataset.nbKey===k&&!n.disabled)?.focus({preventScroll:true});
  }
  return {render(node,evidence){host=node;sources=evidence.filter(s=>s.url);if(!tabs.length){add();if(sources.length)current().history[0]={url:sources[0].url};}draw();},reset(){cancel();voice?.abort();voice=null;pilotKey='';tabs=[];active=0;view='intelligence';sources=[];saved.clear();error='';draft=null;host=null;}};
}
