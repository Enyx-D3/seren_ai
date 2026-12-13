import assert from 'node:assert/strict';
import { researchWeb } from '../app/js/web-research.mjs';
import { searchBrave } from '../app/server/search-provider.mjs';
import { GET } from '../app/api/research.mjs';
import { researchActivity } from '../app/js/workspace.mjs';
import { produceDeterministicV1 } from '../app/js/deterministic-v1.mjs';
const json = (body,status=200) => new Response(JSON.stringify(body),{status});
const item = (n=1) => ({title:'Evidence '+n,url:'https://example.org/source-'+n,excerpt:'Fixture statement '+n});
const wiki = {query:{pages:{1:{title:'Science',fullurl:'https://en.wikipedia.org/wiki/Science',extract:'Fixture encyclopedic excerpt.',index:1}}}};
let passed=0;
async function test(name,fn){await fn();passed++;console.log('PASS',name);}
await test('General search normalization, deduplication, invalid rows and credentials',async()=>{
  const events=[];
  const r=await researchWeb('Evidence?',{onActivity:e=>events.push(e),fetchImpl:async()=>json({provider:'Brave Search',results:[null,item(),item(),{...item(2),url:'https://user:secret@example.org/'},{...item(3),url:'javascript:alert(1)'},...Array.from({length:15},(_,i)=>item(i+4))]})});
  assert.equal(r.status,'live_sources');assert.equal(r.sourceCount,8);assert.equal(new Set(r.evidence.map(s=>s.url)).size,8);assert.doesNotMatch(r.text,/secret|javascript:/);
  assert.deepEqual(events,[{stage:'general_request'},{stage:'general_response',count:8},{stage:'evidence_ready',count:8}]);
});
await test('Provider fallback uses actual events',async()=>{
  const events=[];let calls=0;
  const r=await researchWeb('Evidence?',{onActivity:e=>events.push(e),fetchImpl:async()=>++calls===1?json({},503):json(wiki)});
  assert.equal(r.sourceCount,1);assert.equal(calls,2);assert.match(r.via,/^Wikipedia/);
  assert.deepEqual(events.map(e=>e.stage),['general_request','general_unavailable','wiki_request','wiki_response','evidence_ready']);
});
await test('Empty results and malformed provider rows do not invent answers',async()=>{
  const events=[];let calls=0;
  const r=await researchWeb('Evidence?',{onActivity:e=>events.push(e),fetchImpl:async()=>++calls===1?json({provider:'Brave Search',results:[null]}):json({query:{pages:{a:null}}})});
  assert.equal(r.status,'no_results');assert.equal(r.sourceCount,0);assert.deepEqual(r.evidence,[]);assert.equal(events.at(-1).count,0);
});
await test('Offline honest result',async()=>{
  const events=[];const r=await researchWeb('Evidence?',{onActivity:e=>events.push(e),fetchImpl:async()=>{throw Error('offline')}});
  assert.equal(r.status,'unavailable');assert.equal(r.sourceCount,0);assert.equal(events.at(-1).stage,'wiki_unavailable');
});
await test('Pre-cancelled research issues zero requests',async()=>{
  const c=new AbortController();c.abort();let calls=0;
  await assert.rejects(researchWeb('Evidence?',{signal:c.signal,fetchImpl:async()=>{calls++;return json({})}}),/Stopped/);assert.equal(calls,0);
});
for(const fallback of [false,true])await test('Abort active '+(fallback?'Wikipedia':'general')+' request without further fetch',async()=>{
  const c=new AbortController();let calls=0;let observedAbort=false;let release;
  const started=new Promise(resolve=>{release=resolve});
  const running=researchWeb('Evidence?',{signal:c.signal,fetchImpl:async(_url,{signal})=>{
    calls++;if(fallback&&calls===1)return json({},503);
    return new Promise((resolve,reject)=>{signal.addEventListener('abort',()=>{observedAbort=true;reject(Error('aborted'))},{once:true});release();});
  }});
  await started;c.abort();await assert.rejects(running,/Stopped/);assert.equal(observedAbort,true);assert.equal(calls,fallback?2:1);
});
await test('Abort during response decoding cannot publish evidence',async()=>{
  const c=new AbortController();let calls=0;
  await assert.rejects(researchWeb('Evidence?',{signal:c.signal,fetchImpl:async()=>{calls++;return {ok:true,json:async()=>{c.abort();return {results:[item()]}}}}}),/Stopped/);assert.equal(calls,1);
});
await test('Activity observer failure cannot change research result',async()=>{
  const r=await researchWeb('Evidence?',{onActivity:()=>{throw Error('view error')},fetchImpl:async()=>json({provider:'Brave Search',results:[item()]})});assert.equal(r.sourceCount,1);
});
await test('Activity rendering uses allowlisted labels and validated metrics',()=>{
  assert.deepEqual(researchActivity({meta:{research_activity:[null,{stage:'fake'},{stage:'general_request',elapsedMs:7},{stage:'evidence_ready',count:2,elapsedMs:12},{stage:'wiki_response',count:-1,elapsedMs:NaN}]}}),[{label:'Requesting general search',count:null,elapsedMs:7},{label:'Source filtering complete',count:2,elapsedMs:12},{label:'Wikipedia returned usable excerpts',count:null,elapsedMs:null}]);
});
await test('Exa attribution and cache disclosure survive normalization',async()=>{
  const r=await researchWeb('Evidence?',{fetchImpl:async()=>json({provider:'Exa Search',cached:true,results:[item()]})});
  assert.equal(r.evidence[0].provider,'Exa Search');assert.match(r.via,/Exa Search/);assert.match(r.text,/cached search results/);
});
await test('Unknown provider is never misattributed',async()=>{
  let calls=0;const r=await researchWeb('Evidence?',{fetchImpl:async()=>++calls===1?json({provider:'Unknown',results:[item()]}):json(wiki)});
  assert.equal(r.evidence[0].provider,'Wikipedia');
});
await test('Server provider and request handler retain honest configuration gates',async()=>{
  assert.equal((await searchBrave('Evidence?',{key:''})).status,503);assert.equal((await GET(new Request('https://example.org/api/research?q='))).status,400);
  const response=await searchBrave('Evidence?',{key:'fixture-key',fetchImpl:async(url,opts)=>{assert.equal(url.hostname,'api.search.brave.com');assert.equal(opts.headers['X-Subscription-Token'],'fixture-key');return json({web:{results:[{title:'Evidence <b>',url:'https://example.org',description:'Fixture'}]}})}});
  assert.equal(response.status,200);assert.equal(response.body.results[0].title,'Evidence');assert.doesNotMatch(JSON.stringify(response.body),/fixture-key/);
});
await test('Writer baseline remains source bounded',()=>{
  const source='The release team recorded 120 reports per hour in January. The independent review identified three remaining tasks. The final release requires documented approval from the team.';
  for(const mode of ['summary','report']){const r=produceDeterministicV1(mode,source);assert.equal(r.status,'source_bounded');assert.ok(r.evidence.length>0);for(const e of r.evidence)assert.equal(source.slice(e.offset,e.offset+e.text.length),e.text);}
});
console.log(`Research activity and baseline checks: ${passed}/${passed} PASS`);
