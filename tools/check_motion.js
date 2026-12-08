#!/usr/bin/env node
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const ROOT = path.resolve(__dirname, '..');
const sandbox = { console, Math, Object, Array, Number, String, JSON, RegExp, Error, Uint8Array, performance: { now: () => 0 } };
sandbox.window = sandbox; sandbox.globalThis = sandbox; vm.createContext(sandbox);
for (const f of ['harness.js','motion.js','motion_compose.js','motion_ports.js','motion_ports_normalize.js','motion_registry_runtime.js']) {
  vm.runInContext(fs.readFileSync(path.join(ROOT,'src/lib',f),'utf8'),sandbox,{filename:f});
}
const M=sandbox.MOTION, errors=[];
if(!M){console.error('MOTION registry did not load');process.exit(1)}
const named=Object.keys(M.entries).filter(k=>!k.startsWith('auto:'));
const port=n=>!!(M.portOf&&M.portOf(n));
const counts={
 originalEntrances:named.filter(n=>!port(n)).length,portedEntrances:named.filter(port).length,
 originalEmphasis:Object.keys(M.emphasis).filter(n=>!port(n)).length,portedEmphasis:Object.keys(M.emphasis).filter(port).length,
 originalExits:Object.keys(M.exits).filter(n=>!port(n)).length,portedExits:Object.keys(M.exits).filter(port).length,
 transitions:Object.keys(M.transitions).length,easings:Object.keys(M.ease).length,generated:M.comboCount
};
const expect={originalEntrances:86,portedEntrances:109,originalEmphasis:12,portedEmphasis:18,originalExits:10,portedExits:11,transitions:8,easings:32,generated:100800};
for(const k of Object.keys(expect))if(counts[k]!==expect[k])errors.push(`count ${k}: expected ${expect[k]}, got ${counts[k]}`);
const py=fs.readFileSync(path.join(ROOT,'tools/build_timeline.py'),'utf8');
const block=py.slice(py.indexOf('BASE_MOVES=['),py.indexOf('def words('));
const lists={}; let mt; const rx=/^([A-Z_]+)\s*=\s*\[([\s\S]*?)\]/gm;
while((mt=rx.exec(block)))lists[mt[1]]=[...mt[2].matchAll(/'([A-Za-z0-9_]+)'/g)].map(x=>x[1]);
for(const p of ['BASE_MOVES','COMPOSED_MOVES','PORT_ANIMATE','PORT_MAGIC','PORT_VIVIFY','PORT_TUESDAY','PORT_WOAH','PORTED_CALM','HEADLINE_MOVES','LABEL_MOVES'])for(const n of lists[p]||[])if(!M.entries[n])errors.push(`${p}: missing entrance ${n}`);
for(const n of [...(lists.PORT_EMPHASIS||[]),...(lists.EMPHASIS||[])])if(!M.emphasis[n])errors.push(`missing emphasis ${n}`);
for(const n of lists.PORT_EXITS||[])if(!M.exits[n])errors.push(`missing exit ${n}`);
for(const n of lists.TRANSITIONS||[])if(!M.transitions[n])errors.push(`missing transition ${n}`);
function ok(tf){if(!tf||typeof tf!=='object')return false;for(const k of ['dx','dy','da','ds','sx','sy','alpha','skx','sky'])if(tf[k]!=null&&!Number.isFinite(tf[k]))return false;return true}
function probe(bank,label){for(const [n,fn]of Object.entries(bank))for(const u of [0,.25,.5,.75,1]){try{if(!ok(fn(u,{dist:300,spin:.2,dir:1,amt:.05})))errors.push(`${label} ${n}: invalid transform at ${u}`)}catch(e){errors.push(`${label} ${n}: ${e.message}`);break}}}
probe(M.entries,'entrance');probe(M.emphasis,'emphasis');probe(M.exits,'exit');
for(let s=0;s<200;s++){const fn=M.auto(s,s%2===0);if(!ok(fn(.5,{})))errors.push(`auto:${s} invalid`)}
for(const spec of [
 {move:'acFadeInUp',at:0,dur:.4,emphasis:{move:'acPulse',period:1,cycles:2}},
 {move:'auto:c42',at:0,dur:.4,emphasis:{move:'driftFloat',period:1,amt:3},exit:{move:'acFadeOut',at:.6,dur:.3}},
 {move:'tdStampInSwing',at:0,dur:.4,emphasis:{move:'whPendulum',period:1}}
])for(const t of [0,.2,.5,.8])try{if(!ok(M.element(spec,t)))errors.push(`runtime ${spec.move} invalid at ${t}`)}catch(e){errors.push(`runtime ${spec.move}: ${e.message}`)}
console.log(JSON.stringify(counts,null,2));
if(errors.length){errors.forEach(e=>console.error('ERROR',e));process.exit(1)}
console.log(`motion registry OK: ${counts.originalEntrances+counts.portedEntrances} entrances, ${counts.originalEmphasis+counts.portedEmphasis} emphasis, ${counts.originalExits+counts.portedExits} exits, ${counts.transitions} transitions, ${counts.easings} easings, ${counts.generated.toLocaleString()} generated`);
