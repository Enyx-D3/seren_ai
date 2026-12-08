import { createNativeBrowser } from './native-browser.mjs';
// Read-only workspace. No new inference, external requests or executable HTML.
export function sourceUrl(value) {
  try { const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password ? u.href : null; }
  catch { return null; }
}
export function workspaceMode(message) {
  if (message?.role !== 'assistant' || message.status !== 'done' || message.model_id !== 'deterministic_v1') return null;
  const mode = message.meta?.route_mode;
  return mode === 'research' ? 'sources' : ['summary','report'].includes(mode) ? 'output' : null;
}
export function workspaceEvidence(message) {
  const items = Array.isArray(message?.meta?.citations) ? message.meta.citations : [];
  if(message?.meta?.route_mode === 'research') return items.filter(s=>s && typeof s.title==='string' && typeof s.excerpt==='string').map((s,i)=>({title:s.title,excerpt:s.excerpt,provider:String(s.provider||'Web'),url:sourceUrl(s.url),sourceIndex:Number.isInteger(s.sourceIndex)?s.sourceIndex:i+1}));
  return items.filter(s=>s && typeof s.text==='string' && Number.isInteger(s.line) && s.line>0).map(s=>({text:s.text,line:s.line,offset:s.offset}));
}
// Compare retrieved text, not factual agreement or source independence.
export function compareEvidence(left,right) {
  const normalize = s => String(s??'').normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim();
  const tokens = s => new Set(normalize(s).match(/[\p{L}\p{N}]+/gu)||[]);
  const a=tokens(left?.excerpt),b=tokens(right?.excerpt);
  const shared=[...a].filter(t=>b.has(t)).sort();
  const union=new Set([...a,...b]).size;
  const host=s=>{const u=sourceUrl(s?.url);return u?new URL(u).hostname:null;};
  const lh=host(left),rh=host(right);
  return {sameExcerpt:!!normalize(left?.excerpt)&&normalize(left?.excerpt)===normalize(right?.excerpt),
    sameHost:lh&&rh?lh===rh:null,sharedTerms:shared.slice(0,30),sharedCount:shared.length,
    unionCount:union,overlapPercent:union?Math.round(100*shared.length/union):null};
}
export function evidenceReceipt(citations) {
  const sources=(Array.isArray(citations)?citations:[]).slice(0,8).map(s=>({
    sourceIndex:s.sourceIndex,title:s.title,url:sourceUrl(s.url),provider:s.provider,excerpt:s.excerpt
  }));
  const hosts=[...new Set(sources.map(s=>s.url?new URL(s.url).hostname:null).filter(Boolean))].sort();
  return {format:'seren7-retrieved-evidence-v1',verification:'not_independently_verified',sourceCount:sources.length,
    distinctHosts:hosts,scope:'stored provider excerpts, not full webpages',sources};
}
export function researchActivity(message) {
  const labels = {general_request:'Requesting general search',general_response:'General search returned usable excerpts',general_unavailable:'General search unavailable',wiki_request:'Requesting Wikipedia fallback',wiki_response:'Wikipedia returned usable excerpts',wiki_unavailable:'Wikipedia unavailable',evidence_ready:'Source filtering complete'};
  const events = Array.isArray(message?.meta?.research_activity) ? message.meta.research_activity : [];
  return events.filter(e => e && Object.hasOwn(labels,e.stage)).slice(0,12).map(e => ({label:labels[e.stage],count:Number.isInteger(e.count)&&e.count>=0?e.count:null,elapsedMs:Number.isFinite(e.elapsedMs)&&e.elapsedMs>=0?e.elapsedMs:null}));
}
export function documentBlocks(value) {
  return String(value??'').split(/\r?\n/).filter(line=>line.trim()).map(line=>{
    const m=line.match(/^(#{1,3})\s+(.*)$/);
    return m?{kind:'heading',level:m[1].length,text:m[2]}:{kind:'paragraph',text:line};
  });
}
export function createWorkspace(doc) {
  const panel=doc.getElementById('liveWorkspace'),toggle=doc.getElementById('workspaceToggle'),root=doc.getElementById('app'),win=doc.defaultView;
  let message=null, pending=null, thread=null, mode='sources', selected=0, expanded=false, auto=true, raw=false, dismissed=null, previousFocus=null;
  const read=(key,fallback)=>{try{return win.localStorage.getItem(key)??fallback}catch{return fallback}};
  const write=(key,value)=>{try{win.localStorage.setItem(key,value)}catch{}};
  auto=read('seren-workspace-auto','on')!=='off';
  const initialWidth=Number(read('seren-workspace-width','48'));
  panel.dataset.width=String(Number.isFinite(initialWidth)?Math.min(58,Math.max(34,initialWidth)):48);
  panel.style.setProperty('--ws-width',panel.dataset.width+'vw');
  const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
  const button=(text,action,key)=>{const n=el('button',text,'ws-btn');n.type='button';if(key)n.dataset.wsKey=key;n.addEventListener('click',action);return n;};
  const resize=()=>win.dispatchEvent(new win.Event('resize'));
  const isOverlay=()=>expanded||win.matchMedia('(max-width:1100px)').matches;
  function reconcileOverlay(){
    const overlay=!panel.hidden&&isOverlay();
    panel.setAttribute('role',overlay?'dialog':'complementary');
    if(overlay)panel.setAttribute('aria-modal','true');else panel.removeAttribute('aria-modal');
    for(const id of ['main','sidebar','navRail','engineBar']){const node=doc.getElementById(id);if(node)node.inert=overlay;}
  }
  function setOpen(open,{focus=false}={}){
    const wasOpen=!panel.hidden;
    if(open&&!wasOpen)previousFocus=doc.activeElement;
    if(open){root.classList.remove('nav-open');doc.getElementById('railHistory')?.setAttribute('aria-expanded','false');}
    root.classList.toggle('workspace-open',open);
    panel.hidden=!open;toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',open?'Close workspace':'Open workspace');
    if(!open){expanded=false;root.classList.remove('ws-expanded','ws-browser');}
    reconcileOverlay();
    if(open){render();if(focus||(!wasOpen&&isOverlay()))panel.querySelector('[data-ws-key="close"]')?.focus();}
    else if(wasOpen&&focus)(previousFocus?.isConnected?previousFocus:toggle).focus();
    resize();
  }
  const browser=createNativeBrowser(doc,{close:()=>close(),orbit:()=>orbitGraphic()});
  function close(){dismissed=pending?.id??message?.id;if(mode==='browser')mode=workspaceMode(message)||'sources';setOpen(false,{focus:true});}
  function link(url){const a=el('a','Open original website ↗','ws-link');a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;}
  function statusLine(){
    if(pending)return pending.status==='streaming'?'Processing in the existing engine…':pending.status==='error'?'Latest operation failed.': 'Latest operation stopped.';
    if(!message)return 'Ready · no completed result';
    const receipt=message.meta?.spiral_verification?.status;
    return receipt?String(receipt).replaceAll('_',' '):'Completed · verification not recorded';
  }
  function orbitGraphic(){
    const ns='http://www.w3.org/2000/svg',svg=doc.createElementNS(ns,'svg');
    svg.setAttribute('viewBox','0 0 320 228');svg.setAttribute('aria-hidden','true');svg.setAttribute('class','ws-geometry');
    const g=doc.createElementNS(ns,'g');g.setAttribute('class','ws-geometry-rings');
    [0,30,60,90,120,150].forEach((angle,i)=>{
      const ring=doc.createElementNS(ns,'ellipse');
      for(const [k,v] of Object.entries({cx:160,cy:114,rx:136,ry:43,transform:'rotate('+angle+' 160 114)',class:i%2?'ws-ring-muted':'ws-ring-bright'}))ring.setAttribute(k,v);
      g.append(ring);
    });
    svg.append(g);
    for(const [r,cls] of [[27,'ws-core-halo'],[8,'ws-core']]){
      const circle=doc.createElementNS(ns,'circle');circle.setAttribute('cx','160');circle.setAttribute('cy','114');circle.setAttribute('r',r);circle.setAttribute('class',cls);svg.append(circle);
    }
    return svg;
  }
  function researchOverview(citations,isResearch){
    const card=el('section',null,'ws-research-overview');
    card.append(el('h3','RESEARCH INTELLIGENCE','ws-overview-heading'),orbitGraphic());
    const rows=el('div',null,'ws-overview-rows');
    const providers=[...new Set(citations.map(s=>s.provider).filter(Boolean))];
    const items=[['Retrieved sources',isResearch?String(citations.length):'—'],['Evidence provider',isResearch&&providers.length?providers.join(', '):'Not retrieved'],['Verification',isResearch?'Not independently verified':'No research result']];
    for(const [label,value] of items){const row=el('div',null,'ws-overview-row');row.append(el('span',label,'ws-overview-label'),el('span',value,'ws-overview-value'));rows.append(row);}
    card.append(rows);return card;
  }
  function render(){
    if(panel.hidden)return;
    const key=panel.contains(doc.activeElement)?doc.activeElement.dataset.wsKey:null;
    const scroll=panel.querySelector('.ws-content')?.scrollTop||0;
    root.classList.toggle('ws-browser',mode==='browser');
    if(mode==='browser'){let host=panel.querySelector('.nb-shell');if(!host){host=el('div');panel.replaceChildren(host);}browser.render(host,message?.meta?.route_mode==='research'?workspaceEvidence(message):[]);return;}
    panel.replaceChildren();
    const head=el('div',null,'ws-head');
    const brand=el('div',null,'ws-brand');brand.append(el('span','◉','ws-orbit'),el('span','Live Workspace','ws-kicker'));
    head.append(brand,button(expanded?'Restore':'Expand',()=>{expanded=!expanded;root.classList.toggle('ws-expanded',expanded);reconcileOverlay();render();resize();},'expand'),button('Close',close,'close'));
    const title=el('h2',mode==='sources'?'Research sources':mode==='web'?'Source preview':'Document output');
    const receipt=el('p',statusLine(),'ws-status');receipt.setAttribute('role','status');
    const controls=el('div',null,'ws-controls');controls.setAttribute('role','group');controls.setAttribute('aria-label','Workspace views');
    const switchMode=id=>{mode=id;raw=false;render();panel.querySelector('.ws-content')?.scrollTo(0,0);};
    for(const [id,label] of [['sources','Sources'],['web','Web'],['output','Output']]){
      const b=button(label,()=>switchMode(id),'mode-'+id);b.setAttribute('aria-pressed',String(mode===id));controls.append(b);
    }
    const data=button('Data',()=>{},'mode-data');data.disabled=true;data.title='Data viewer is not integrated yet';controls.append(data);
    const settings=el('div',null,'ws-settings');
    const label=el('label','Auto-open '),check=el('input');check.type='checkbox';check.checked=auto;check.dataset.wsKey='auto';
    check.onchange=()=>{auto=check.checked;write('seren-workspace-auto',auto?'on':'off')};label.append(check);
    const width=el('input');width.type='range';width.min='34';width.max='58';width.value=panel.dataset.width;width.setAttribute('aria-label','Workspace width');width.dataset.wsKey='width';
    width.oninput=()=>{panel.dataset.width=width.value;panel.style.setProperty('--ws-width',width.value+'vw');write('seren-workspace-width',width.value);resize();};
    settings.append(label,width);
    if(mode==='web')settings.append(button('Open browser',()=>{mode='browser';expanded=false;root.classList.remove('ws-expanded');reconcileOverlay();render();panel.querySelector('[data-nb-key=address]')?.focus();resize();},'open-browser'));
    const content=el('div',null,'ws-content');content.setAttribute('tabindex','0');content.setAttribute('aria-label',title.textContent);
    const citations=workspaceEvidence(message),isResearch=message?.meta?.route_mode==='research';
    const activity=researchActivity(pending||message);
    if(activity.length && mode==='sources'){
      const timeline=el('details',null,'ws-evidence ws-activity');timeline.open=pending?.status==='streaming';
      timeline.append(el('summary','Research activity · '+activity.length+' events'));
      for(const event of activity)timeline.append(el('p',event.label+(event.count===null?'':' · '+event.count+' sources')+(event.elapsedMs===null?'':' · '+event.elapsedMs+' ms')));
      content.append(timeline);
    }
    if(mode==='sources')content.append(researchOverview(citations,isResearch));
    if(mode==='sources'&&isResearch&&citations.length){
      const evidence=el('details',null,'ws-evidence ws-compare');
      const receiptData=evidenceReceipt(citations);
      evidence.append(el('summary','Compare & export evidence'),el('p',receiptData.sourceCount+' retrieved excerpts · '+receiptData.distinctHosts.length+' distinct hostnames. Hostnames do not establish independence.','ws-note'));
      const save=button('Download evidence JSON',()=>{
        const url=win.URL.createObjectURL(new win.Blob([JSON.stringify(receiptData,null,2)+'\n'],{type:'application/json'}));
        const a=el('a');a.href=url;a.download='seren7-retrieved-evidence.json';a.click();win.setTimeout(()=>win.URL.revokeObjectURL(url),1000);
      },'export-evidence');evidence.append(save);
      if(citations.length>1){
        const choices=el('div',null,'ws-card-actions');
        const select=(label,initial)=>{const wrapper=el('label',label+' '),input=el('select');input.setAttribute('aria-label',label);
          citations.forEach((s,i)=>{const o=el('option','Source '+s.sourceIndex+' — '+s.title);o.value=String(i);input.append(o);});input.value=String(initial);wrapper.append(input);choices.append(wrapper);return input;};
        const a=select('First source',0),b=select('Second source',1),result=el('div',null,'ws-comparison-result');
        function compare(){result.replaceChildren();const left=citations[Number(a.value)],right=citations[Number(b.value)];
          if(left===right){result.append(el('p','Choose two different sources.'));return;}
          const report=compareEvidence(left,right);
          result.append(el('p',(report.overlapPercent===null?'No comparable terms':report.overlapPercent+'% unique-term overlap')+' · '+(report.sameExcerpt?'Same normalized excerpt':'Different normalized excerpts')+' · '+(report.sameHost===null?'Hostname unavailable':report.sameHost?'Same hostname':'Different hostnames')),
            el('p','Text overlap is not agreement, accuracy, or independent confirmation.','ws-note'));
          if(report.sharedCount)result.append(el('p','Shared terms ('+report.sharedCount+'): '+report.sharedTerms.join(', ')));
          const grid=el('div',null,'ws-compare-grid');for(const source of [left,right]){const card=el('article',null,'ws-card');card.append(el('small','SOURCE '+source.sourceIndex+' · '+source.provider),el('h3',source.title),el('p',source.excerpt));if(source.url)card.append(link(source.url));grid.append(card);}result.append(grid);
        }
        a.onchange=b.onchange=compare;evidence.append(choices,result);compare();
      }else evidence.append(el('p','Retrieve at least two sources for pairwise comparison.','ws-note'));
      content.append(evidence);
    }
    if(!message){
      const empty=el('div',null,'ws-empty');empty.append(el('span','◉','ws-empty-orbit'),el('h3',pending?'Waiting for a result':'Your workspace is ready'),el('p',pending?'The engine has not returned a completed result.':'Run Smart Research, Perfect Summaries or Professional Reports to see the actual result here.'));content.append(empty);
    }else if(mode==='output'){
      const actions=el('div',null,'ws-doc-actions');
      actions.append(button(raw?'Reading view':'Exact text',()=>{raw=!raw;render()},'raw'),button('Download text',()=>{
        const url=win.URL.createObjectURL(new win.Blob([message.content||''],{type:'text/plain;charset=utf-8'}));
        const a=el('a');a.href=url;a.download='seren7-output.txt';a.click();win.setTimeout(()=>win.URL.revokeObjectURL(url),1000);
      },'download'));
      content.append(actions);
      if(raw)content.append(el('pre',message.content||'No output','ws-document'));
      else{
        const article=el('article',null,'ws-document ws-reading');
        for(const block of documentBlocks(message.content))article.append(el(block.kind==='heading'?'h'+Math.min(4,block.level+1):'p',block.text));
        content.append(article);
      }
      if(!isResearch&&citations.length){
        const evidence=el('details',null,'ws-evidence');evidence.append(el('summary','Source evidence · '+citations.length));
        for(const s of citations)evidence.append(el('p','Line '+s.line+' — '+s.text));
        content.append(evidence);
      }
    }else if(!isResearch||!citations.length){
      content.append(el('p',isResearch?'No web evidence was returned. See Output for the engine’s result.':'This result is based on supplied text. See Output for its evidence.'));
    }else if(mode==='sources'){
      content.append(el('p',citations.length+' retrieved source'+(citations.length===1?'':'s')+' · '+(message.meta.via||'Web excerpts'),'ws-source-count'));
      citations.forEach((s,i)=>{
        const card=el('article',null,'ws-card');card.append(el('small','SOURCE '+s.sourceIndex+' · '+s.provider),el('h3',s.title),el('p',s.excerpt));
        if(s.url){const domain=el('p',new URL(s.url).hostname,'ws-domain');const actions=el('div',null,'ws-card-actions');actions.append(button('Preview source',()=>{selected=i;switchMode('web')},'source-'+i),link(s.url));card.append(domain,actions);}
        content.append(card);
      });
    }else{
      const s=citations[Math.min(selected,citations.length-1)];
      const nav=el('div',null,'ws-card-actions');const back=button('Previous',()=>{selected--;render()},'prev');back.disabled=selected<=0;const next=button('Next',()=>{selected++;render()},'next');next.disabled=selected>=citations.length-1;
      nav.append(back,el('span',(selected+1)+' / '+citations.length,'ws-domain'),next);
      const article=el('article',null,'ws-document ws-reading');
      article.append(el('small','RETRIEVED EXCERPT · NOT A LIVE EMBED'),el('h3',s.title),el('p',s.excerpt));
      if(s.url)article.append(el('p',new URL(s.url).hostname,'ws-domain'),link(s.url));
      content.append(nav,article,el('p','Full pages open in a new tab. Retrieved excerpts are not independently verified.','ws-note'));
    }
    const footer=el('div',null,'ws-footer');footer.append(el('span','Visual Workspace'),button(expanded?'Restore view':'Expand view',()=>{expanded=!expanded;root.classList.toggle('ws-expanded',expanded);reconcileOverlay();render();resize();},'footer-expand'));
    panel.append(head,controls,title,receipt,content,settings,footer);
    content.scrollTop=scroll;
    if(key){const target=[...panel.querySelectorAll('[data-ws-key]')].find(n=>n.dataset.wsKey===key);target?.focus({preventScroll:true});}
  }
  toggle.addEventListener('click',()=>panel.hidden?setOpen(true,{focus:true}):close());
  win.addEventListener('resize',reconcileOverlay);
  panel.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();close();}
    if(e.key==='Tab'&&isOverlay()){
      const focusable=[...panel.querySelectorAll('button:not(:disabled),a[href],input,[tabindex="0"],summary')].filter(n=>n.getClientRects().length);
      const first=focusable[0],last=focusable.at(-1);
      if(e.shiftKey&&doc.activeElement===first){e.preventDefault();last?.focus();}
      else if(!e.shiftKey&&doc.activeElement===last){e.preventDefault();first?.focus();}
    }
  });
  return{
    activity(answer){if(pending?.id===answer?.id){pending=answer;if(!panel.hidden&&mode==='sources')render();}},
    closeBrowser(){if(mode==='browser'&&!panel.hidden)close();},
    openView(view){if(!['sources','web','output','browser'].includes(view))return;mode=view;raw=false;if(view==='browser'){expanded=false;root.classList.remove('ws-expanded');}setOpen(true,{focus:true});if(view==='browser')panel.querySelector('[data-nb-key=address]')?.focus();},
    sync(id,messages){
      const changed=thread!==id;
      if(changed){browser.reset();if(thread!=null)setOpen(false);thread=id;message=null;pending=null;dismissed=null;selected=0;raw=false;mode='sources';}
      const latest=[...(messages||[])].reverse().find(m=>m.role==='assistant')||null;
      pending=latest&&!workspaceMode(latest)?latest:null;
      const eligible=[...(messages||[])].reverse().find(m=>workspaceMode(m))||null;
      if(message?.id!==eligible?.id){selected=0;raw=false;if(mode!=='browser')mode=workspaceMode(eligible)||'sources';}
      message=eligible;
      render();
    },
    present(answer){const next=workspaceMode(answer);if(!next)return;message=answer;pending=null;if(mode==='browser'&&!panel.hidden){render();return;}mode=next;selected=0;raw=false;if(auto&&dismissed!==answer.id)setOpen(true);else render();}
  };
}
