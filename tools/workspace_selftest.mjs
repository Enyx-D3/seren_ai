import assert from 'node:assert/strict';
import {sourceUrl,workspaceMode,workspaceEvidence,documentBlocks} from '../app/js/workspace.mjs';
assert.equal(sourceUrl('https://example.org/a'),'https://example.org/a');
for(const u of ['javascript:alert(1)','http://example.org','https://user:pw@example.org','bad'])assert.equal(sourceUrl(u),null);
const message={role:'assistant',status:'done',model_id:'deterministic_v1',meta:{route_mode:'research'}};
assert.equal(workspaceMode(message),'sources');
assert.equal(workspaceMode({...message,meta:{route_mode:'report'}}),'output');
assert.equal(workspaceMode({...message,status:'streaming'}),null);
assert.equal(workspaceMode({...message,role:'user'}),null);
assert.deepEqual(workspaceEvidence({...message,meta:{route_mode:'research',citations:[null,{title:'A',excerpt:'<img>',url:'javascript:alert(1)',provider:'Fixture'}]}}),[{title:'A',excerpt:'<img>',provider:'Fixture',url:null,sourceIndex:1}]);
assert.deepEqual(workspaceEvidence({...message,meta:{route_mode:'report',citations:[{line:1,text:'A',offset:0},{line:-1,text:'B'}]}}),[{line:1,text:'A',offset:0}]);
assert.deepEqual(documentBlocks('# Report\n\n## Section\n<literal>'),[{kind:'heading',level:1,text:'Report'},{kind:'heading',level:2,text:'Section'},{kind:'paragraph',text:'<literal>'}]);
console.log('workspace routing, evidence, document and URL tests PASS');

import {browserAddress} from '../app/js/native-browser.mjs';
assert.equal(browserAddress('example.org/a'),'https://example.org/a');
assert.equal(browserAddress('https://example.org/'),'https://example.org/');
for(const url of ['javascript:alert(1)','http://example.org','https://u:p@example.org','file:///etc/passwd','hello world',''])assert.equal(browserAddress(url),null);
console.log('native browser address validation PASS');
