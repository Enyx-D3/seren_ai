import assert from 'node:assert/strict';
import {compareEvidence,evidenceReceipt} from '../app/js/workspace.mjs';
import {researchWeb} from '../app/js/web-research.mjs';
const a={sourceIndex:1,title:'A',url:'https://example.org/a',provider:'Fixture',excerpt:'Water temperature 20 °C.'};
const b={sourceIndex:2,title:'B',url:'https://example.net/b',provider:'Fixture',excerpt:'Water temperature 25 °C.'};
let n=0;
async function test(label,fn){await fn();n++;console.log('PASS',label);}
await test('Identical text and different hosts do not imply independence',()=>{const r=compareEvidence(a,{...a,url:b.url,excerpt:' WATER  TEMPERATURE 20 °C. '});assert.equal(r.sameExcerpt,true);assert.equal(r.sameHost,false);assert.equal(r.overlapPercent,100);});
await test('Different quantities retain exact excerpts, not agreement',()=>{const r=compareEvidence(a,b);assert.equal(r.sameExcerpt,false);assert.equal(r.overlapPercent,60);assert.deepEqual(r.sharedTerms,['c','temperature','water']);});
await test('No shared terms',()=>{assert.equal(compareEvidence({excerpt:'alpha'},{excerpt:'beta'}).overlapPercent,0);});
await test('Empty terms do not yield 100 percent',()=>{assert.equal(compareEvidence({excerpt:'!'},{excerpt:'?'}).overlapPercent,null);});
await test('Unicode words and normalization',()=>{assert.equal(compareEvidence({excerpt:'বাংলা ভাষা'},{excerpt:'বাংলা ভাষা'}).overlapPercent,100);assert.equal(compareEvidence({excerpt:'ＦＯＯ'},{excerpt:'foo'}).overlapPercent,100);});
await test('Same hostname and invalid hostname',()=>{assert.equal(compareEvidence(a,{...b,url:'https://example.org/b'}).sameHost,true);assert.equal(compareEvidence(a,{...b,url:'javascript:alert(1)'}).sameHost,null);});
await test('Receipt preserves exact strings and source indices',()=>{const r=evidenceReceipt([a,b]);assert.deepEqual(r.sources,[a,b]);assert.equal(r.sourceCount,2);assert.deepEqual(r.distinctHosts,['example.net','example.org']);assert.equal(r.verification,'not_independently_verified');});
await test('Receipt does not export unsafe links',()=>{assert.equal(evidenceReceipt([{...a,url:'https://u:p@example.org'}]).sources[0].url,null);});
await test('Receipt bounded to eight sources',()=>{assert.equal(evidenceReceipt(Array(12).fill(a)).sourceCount,8);});
await test('Non-string provider payload discarded',async()=>{const r=await researchWeb('Fixture?',{fetchImpl:async()=>new Response(JSON.stringify({provider:'Exa Search',results:[{title:{name:'false'},url:a.url,excerpt:a.excerpt},{title:'A',url:a.url,excerpt:{value:'false'}},{title:b.title,url:b.url,excerpt:b.excerpt}]}))});assert.equal(r.sourceCount,1);assert.equal(r.evidence[0].excerpt,b.excerpt);});
console.log('Evidence comparison checks: '+n+'/'+n+' PASS');
