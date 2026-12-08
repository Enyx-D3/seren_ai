// Dynamic workspace: read-only presentation of real conversation results.
export function sourceUrl(value) {
  try { const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password ? u.href : null; }
  catch { return null; }
}
export function workspaceMode(message) {
  if (message?.role !== 'assistant' || message.status !== 'done' || message.model_id !== 'deterministic_v1') return null;
  const mode = message.meta?.route_mode;
  return mode === 'research' ? 'sources' : ['summary','report'].includes(mode) ? 'output' : null;
}
export function createWorkspace(doc) {
  const panel = doc.getElementById('liveWorkspace'), toggle = doc.getElementById('workspaceToggle');
  const root = doc.getElementById('app');
  let message = null, thread = null, mode = 'sources', selected = 0, expanded = false, auto = true;
  try { auto = doc.defaultView.localStorage.getItem('seren-workspace-auto') !== 'off'; } catch {}
  const el = (tag, text, cls) => { const n = doc.createElement(tag); if(text != null) n.textContent = text; if(cls) n.className = cls; return n; };
  const button = (text, action) => { const n = el('button',text,'ws-btn'); n.type='button'; n.addEventListener('click',action); return n; };
  function setOpen(open) {
    panel.hidden = !open; toggle.setAttribute('aria-expanded',String(open)); toggle.setAttribute('aria-label',open?'Close workspace':'Open workspace');
    if (!open) { expanded=false; root.classList.remove('ws-expanded'); }
    if (open) render();
    doc.defaultView.dispatchEvent(new Event('resize'));
  }
  function close() { setOpen(false); toggle.focus(); }
  function link(url) { const a=el('a','Open original website ↗','ws-link'); a.href=url; a.target='_blank'; a.rel='noopener noreferrer'; return a; }
  function render() {
    if(panel.hidden) return;
    panel.replaceChildren();
    const head=el('div',null,'ws-head');
    head.append(el('span','LIVE WORKSPACE','ws-kicker'),button(expanded?'Restore':'Expand',()=>{expanded=!expanded;root.classList.toggle('ws-expanded',expanded);render();}),button('Close',close));
    const title=el('h2',mode==='sources'?'Research sources':mode==='web'?'Source preview':'Document output');
    const controls=el('div',null,'ws-controls');
    for(const [id,label] of [['sources','Sources'],['web','Web'],['output','Output']]){
      const b=button(label,()=>{mode=id;render();}); b.setAttribute('aria-pressed',String(mode===id));controls.append(b);
    }
    const settings=el('div',null,'ws-settings');
    const label=el('label','Auto-open '),check=el('input');check.type='checkbox';check.checked=auto;
    check.onchange=()=>{auto=check.checked;try{doc.defaultView.localStorage.setItem('seren-workspace-auto',auto?'on':'off')}catch{}};
    label.append(check);
    const width=el('input');width.type='range';width.min='34';width.max='58';width.value=panel.dataset.width||'42';width.setAttribute('aria-label','Workspace width');
    width.oninput=()=>{panel.dataset.width=width.value;panel.style.setProperty('--ws-width',width.value+'vw');doc.defaultView.dispatchEvent(new Event('resize'));};
    settings.append(label,width);
    const content=el('div',null,'ws-content');
    const citations=message?.meta?.route_mode==='research' && Array.isArray(message.meta.citations)?message.meta.citations:[];
    if(!message) content.append(el('p','No completed result in this conversation. Research or write to populate the workspace.'));
    else if(mode==='output') content.append(el('pre',message.content||'No output','ws-document'));
    else if(!citations.length) content.append(el('p','No web evidence available for this result.'));
    else if(mode==='sources'){
      content.append(el('p',message.meta.via||'Retrieved source excerpts'));
      citations.forEach((s,i)=>{
        const card=el('article',null,'ws-card');card.append(el('small','SOURCE '+(i+1)+' · '+(s.provider||'Web')),el('h3',String(s.title||'Untitled')),el('p',String(s.excerpt||'')));
        const u=sourceUrl(s.url);if(u){card.append(button('Preview source',()=>{selected=i;mode='web';render()}),link(u));}
        content.append(card);
      });
    }else{
      const s=citations[Math.min(selected,citations.length-1)],u=sourceUrl(s.url);
      content.append(el('small','RETRIEVED EXCERPT · NOT A LIVE EMBED'),el('h3',String(s.title||'Untitled')),el('p',String(s.excerpt||'')));
      if(u)content.append(link(u));
      content.append(el('p','Full pages open in a new tab. This preview does not bypass website embedding restrictions.'));
    }
    panel.append(head,title,controls,settings,content);
  }
  toggle.addEventListener('click',()=>panel.hidden?setOpen(true):close());
  panel.addEventListener('keydown',e=>{if(e.key==='Escape')close()});
  return {
    sync(id,messages){
      const next=[...(messages||[])].reverse().find(m=>m.role==='assistant')||null;
      const eligible=workspaceMode(next)?next:null;
      if(thread!==id || message?.id!==eligible?.id){selected=0;mode=workspaceMode(eligible)||'sources';}
      thread=id;message=eligible;render();
    },
    present(answer){const next=workspaceMode(answer);if(!next)return;message=answer;mode=next;selected=0;if(auto)setOpen(true);else render();}
  };
}
