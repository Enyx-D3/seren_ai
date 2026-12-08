// Read-only workspace. No new inference or executable source HTML. External frame loads require an explicit click.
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
export function researchActivity(message) {
  const labels = {general_request:'Requesting general search',general_response:'General search returned usable excerpts',general_unavailable:'General search unavailable',wiki_request:'Requesting Wikipedia fallback',wiki_response:'Wikipedia returned usable excerpts',wiki_unavailable:'Wikipedia unavailable',evidence_ready:'Source filtering complete'};
  const events=Array.isArray(message?.meta?.research_activity)?message.meta.research_activity:[];
  return events.filter(e=>e&&Object.hasOwn(labels,e.stage)).map(e=>({label:labels[e.stage],count:Number.isInteger(e.count)&&e.count>=0?e.count:null,elapsedMs:Number.isFinite(e.elapsedMs)&&e.elapsedMs>=0?e.elapsedMs:null}));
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
  const initialWidth=Number(read('seren-workspace-width','42'));
  panel.dataset.width=String(Number.isFinite(initialWidth)?Math.min(58,Math.max(34,initialWidth)):42);
  panel.style.setProperty('--ws-width',panel.dataset.width+'vw');
  const el=(tag,text,cls)=>{const n=doc.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
  const button=(text,action,key)=>{const n=el('button',text,'ws-btn');n.type='button';if(key)n.dataset.wsKey=key;n.addEventListener('click',action);return n;};
  const resize=()=>win.dispatchEvent(new win.Event('resize'));
  const isOverlay=()=>expanded||win.matchMedia('(max-width:1100px)').matches;
  function reconcileOverlay(){
    const overlay=!panel.hidden&&isOverlay();
    panel.setAttribute('role',overlay?'dialog':'complementary');
    if(overlay)panel.setAttribute('aria-modal','true');else panel.removeAttribute('aria-modal');
    for(const id of ['main','sidebar']){const node=doc.getElementById(id);if(node)node.inert=overlay;}
  }
  function setOpen(open,{focus=false}={}){
    const wasOpen=!panel.hidden;
    if(open&&!wasOpen)previousFocus=doc.activeElement;
    panel.hidden=!open;toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',open?'Close workspace':'Open workspace');
    if(!open){expanded=false;root.classList.remove('ws-expanded');}
    reconcileOverlay();
    if(open){render();if(focus||(!wasOpen&&isOverlay()))panel.querySelector('[data-ws-key="close"]')?.focus();}
    else if(wasOpen&&focus)(previousFocus?.isConnected?previousFocus:toggle).focus();
    resize();
  }
  function close(){dismissed=pending?.id??message?.id;setOpen(false,{focus:true});}
  function link(url){const a=el('a','Open original website ↗','ws-link');a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;}
  function statusLine(){
    if(pending)return pending.status==='streaming'?'Processing in the existing engine…':pending.status==='error'?'Latest operation failed.': 'Latest operation stopped.';
    if(!message)return 'Ready · no completed result';
    const receipt=message.meta?.spiral_verification?.status;
    return receipt?String(receipt).replaceAll('_',' '):'Completed · verification not recorded';
  }
  function render(){
    if(panel.hidden)return;
    const key=panel.contains(doc.activeElement)?doc.activeElement.dataset.wsKey:null;
    const scroll=panel.querySelector('.ws-content')?.scrollTop||0;
    panel.replaceChildren();
    const head=el('div',null,'ws-head');
    const brand=el('div',null,'ws-brand');brand.append(el('span','◉','ws-orbit'),el('span','LIVE WORKSPACE','ws-kicker'));
    head.append(brand,button(expanded?'Restore':'Expand',()=>{expanded=!expanded;root.classList.toggle('ws-expanded',expanded);reconcileOverlay();render();resize();},'expand'),button('Close',close,'close'));
    const title=el('h2',mode==='sources'?'Research sources':mode==='web'?'Source preview':mode==='compare'?'Compare evidence':'Document output');
    const receipt=el('p',statusLine(),'ws-status');receipt.setAttribute('role','status');
    const controls=el('div',null,'ws-controls');controls.setAttribute('role','group');controls.setAttribute('aria-label','Workspace views');
    const switchMode=id=>{mode=id;raw=false;render();panel.querySelector('.ws-content')?.scrollTo(0,0);};
    for(const [id,label] of [['sources','Sources'],['web','Web'],['compare','Compare'],['output','Output']]){
      const b=button(label,()=>switchMode(id),'mode-'+id);b.setAttribute('aria-pressed',String(mode===id));controls.append(b);
    }
    const settings=el('div',null,'ws-settings');
    const label=el('label','Auto-open '),check=el('input');check.type='checkbox';check.checked=auto;check.dataset.wsKey='auto';
    check.onchange=()=>{auto=check.checked;write('seren-workspace-auto',auto?'on':'off')};label.append(check);
    const width=el('input');width.type='range';width.min='34';width.max='58';width.value=panel.dataset.width;width.setAttribute('aria-label','Workspace width');width.dataset.wsKey='width';
    width.oninput=()=>{panel.dataset.width=width.value;panel.style.setProperty('--ws-width',width.value+'vw');write('seren-workspace-width',width.value);resize();};
    settings.append(label,width);
    const content=el('div',null,'ws-content');content.setAttribute('tabindex','0');content.setAttribute('aria-label',title.textContent);
    const citations=workspaceEvidence(message),isResearch=message?.meta?.route_mode==='research';
    const activity=researchActivity(pending||message);
    if(activity.length){const timeline=el('details',null,'ws-evidence ws-activity');timeline.open=!!pending;timeline.append(el('summary','Research activity · '+activity.length+' events'));for(const event of activity){const line=event.label+(event.count===null?'':' · '+event.count+' sources')+(event.elapsedMs===null?'':' · '+event.elapsedMs+' ms');timeline.append(el('p',line));}content.append(timeline);}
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
    }else if(mode==='compare'){
      content.append(el('p','Compare retrieved excerpts side by side. Similar wording is not independent confirmation.','ws-note'));
      const grid=el('div',null,'ws-compare');
      for(const s of citations){const card=el('article',null,'ws-card');card.append(el('small','SOURCE '+s.sourceIndex+' · '+s.provider),el('h3',s.title),el('p',s.excerpt));if(s.url)card.append(link(s.url));grid.append(card);}content.append(grid);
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
      if(s.url){
        article.append(el('p',new URL(s.url).hostname,'ws-domain'),link(s.url));
        const preview=el('div',null,'ws-frame-slot');
        const load=button('Load webpage preview',()=>{
          if(preview.querySelector('iframe'))return;
          const frame=el('iframe',null,'ws-frame');
          frame.title='Restricted webpage preview: '+s.title;
          frame.setAttribute('sandbox','');
          frame.referrerPolicy='no-referrer';
          frame.src=s.url;
          const unload=button('Close webpage preview',()=>{preview.replaceChildren();load.disabled=false;load.focus();});
          load.disabled=true;preview.append(el('p','Preview requested. The website may block embedding or require scripts. We cannot confirm cross-origin rendering. Use the original link if blank.','ws-note'),unload,frame);
        },'load-frame');
        article.append(load,el('p','Loading contacts the source website. Scripts, forms and same-origin access are disabled.','ws-note'),preview);
      }
      content.append(nav,article,el('p','Retrieved excerpts are not independently verified. Full pages remain accessible via their original link.','ws-note'));
    }
    panel.append(head,title,receipt,controls,settings,content);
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
    sync(id,messages){
      const changed=thread!==id;
      if(changed){if(thread!=null)setOpen(false);thread=id;message=null;pending=null;dismissed=null;selected=0;raw=false;mode='sources';}
      const latest=[...(messages||[])].reverse().find(m=>m.role==='assistant')||null;
      pending=latest&&!workspaceMode(latest)?latest:null;
      const eligible=[...(messages||[])].reverse().find(m=>workspaceMode(m))||null;
      if(message?.id!==eligible?.id){selected=0;raw=false;mode=workspaceMode(eligible)||'sources';}
      message=eligible;
      render();
    },
    activity(answer){if(answer?.id===pending?.id){pending=answer;if(!panel.hidden)render();}},
    present(answer){const next=workspaceMode(answer);if(!next)return;message=answer;pending=null;mode=next;selected=0;raw=false;if(auto&&dismissed!==answer.id)setOpen(true);else render();}
  };
}
