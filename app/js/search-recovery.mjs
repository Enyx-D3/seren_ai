// Upstream refusal recovery. No automatic retry or substitution of Google results.
export function googleQuery(address) {
  try {
    const u = new URL(address);
    if (u.protocol !== 'https:' || u.username || u.password || u.port || !['google.com','www.google.com'].includes(u.hostname) || u.pathname !== '/search') return '';
    const q = (u.searchParams.get('q') || '').trim();
    return q.length <= 400 ? q : '';
  } catch { return ''; }
}
export function createSearchRecovery({ doc, research, open, read, redraw }) {
  let state = null, generation = 0, pending = null;
  const clear = () => { generation++; pending?.abort(); pending = null; state = null; };
  const show = (address) => { clear(); state = { mode: 'recovery', query: googleQuery(address), phase: 'idle', results: [], label: '' }; };
  const element = (tag, text, cls) => { const n = doc.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
  const safeUrl = (value) => { try { const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password && !u.port ? u.href : null; } catch { return null; } };
  async function search(query) {
    if (!state || pending) return;
    query = String(query || '').trim();
    state.query = query.slice(0, 400);
    if (!query || query.length > 400) { state.phase = 'invalid'; redraw(); return; }
    const controller = new AbortController(), epoch = ++generation;
    pending = controller; state.phase = 'loading'; state.results = []; state.label = ''; redraw();
    try {
      const response = await research(query, { signal: controller.signal });
      if (generation !== epoch || controller.signal.aborted || !state) return;
      const results = (Array.isArray(response?.evidence) ? response.evidence : []).slice(0, 8).flatMap(item => {
        const url = safeUrl(item?.url);
        if (!url || typeof item.title !== 'string' || typeof item.excerpt !== 'string' || !['Exa Search','Brave Search','Wikipedia'].includes(item.provider)) return [];
        return [{ url, title: item.title.slice(0, 180), excerpt: item.excerpt.slice(0, 1100), provider: item.provider }];
      });
      state.results = response?.status === 'live_sources' ? results : [];
      state.phase = state.results.length ? 'results' : response?.status === 'no_results' ? 'empty' : 'unavailable';
      state.label = state.results.length && state.results.every(r => r.provider === 'Wikipedia') ? 'Wikipedia encyclopedic sources only' : 'Alternative research sources';
    } catch { if (generation === epoch && state) state.phase = 'unavailable'; }
    finally { if (generation === epoch) { pending = null; redraw(); } }
  }
  function start(query) { clear(); state={mode:'search',query:'',phase:'idle',results:[],label:''}; void search(query); }
  function render() {
    if (!state) return null;
    const panel = element('section', null, 'nb-picks nb-search-recovery');
    const isRecovery=state.mode==='recovery';
    panel.setAttribute('aria-label',isRecovery?'Alternative research after website rate limit':'Independent search engine');
    panel.append(element('h3',isRecovery?'Search alternative sources':'Search engine'),element('p',isRecovery?'The website rate-limited this hosted browser (HTTP 429). Seren7 will not retry automatically. You can choose to send a query to the existing research providers instead. These are not Google results.':'Search retrieves provider excerpts without opening Chromium. Read a source with the Fetch engine or open its interactive Original lens.'));
    const form = element('form', null, 'nb-toolbar'), input = element('input');
    input.type = 'search'; input.maxLength = 400; input.value = state.query; input.placeholder = 'Enter search terms'; input.setAttribute('aria-label',isRecovery?'Alternative research query':'Search query');
    input.disabled = !!pending; input.oninput = () => { state.query = input.value; };
    const submit = element('button','Search sources','nb-btn'); submit.type = 'submit'; submit.disabled = !!pending;
    form.append(input,submit); form.onsubmit = e => { e.preventDefault(); void search(input.value); }; panel.append(form);
    const status = element('p',({idle:'No alternative search has been sent.',loading:'Retrieving alternative sources…',invalid:'Enter a query of 1–400 characters.',empty:'No usable alternative sources found.',unavailable:'Alternative research is unavailable. No results are claimed.',results:state.label})[state.phase]); status.setAttribute('role','status');panel.append(status);
    if (pending) { const stop = element('button','Stop research','nb-btn'); stop.type='button'; stop.onclick=()=>{generation++;pending?.abort();pending=null;state.phase='idle';redraw();};panel.append(stop); }
    for (const item of state.results) {
      const card = element('article'); card.append(element('small',item.provider),element('h3',item.title),element('p',item.excerpt));
      if(read){const reader=element('button','Read source in Seren7','nb-btn');reader.type='button';reader.onclick=()=>read(item.url);card.append(reader);}
      const button = element('button','Open source in Seren7','nb-btn'); button.type='button'; button.onclick=()=>open(item.url); card.append(button); panel.append(card);
    }
    if (state.results.length) panel.append(element('p','Retrieved source excerpts, not independently verified. Open a source to inspect it.','nb-muted'));
    return panel;
  }
  return { show, start, clear, render, get active() { return state !== null; } };
}
