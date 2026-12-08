#!/usr/bin/env node
// check_motion.js - loads the motion libraries outside a browser and verifies that
//   1. every move name the timeline builder can emit exists in the MOTION registry,
//   2. the documented counts (86 original + 109 ported entrances, 18 ported emphasis,
//      11 ported exits, 100,800 generated combinations) are what the code really registers.
// Runs in CI (smoke-test.yml) and locally: node tools/check_motion.js
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const sandbox = { console, Math, Object, Array, Number, String, JSON, RegExp, Error, Uint8Array, performance: { now: () => 0 } };
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

for (const f of ['harness.js', 'motion.js', 'motion_compose.js', 'motion_ports.js', 'motion_ports_normalize.js']) {
  const p = path.join(ROOT, 'src/lib', f);
  vm.runInContext(fs.readFileSync(p, 'utf8'), sandbox, { filename: f });
}
const M = sandbox.MOTION;
if (!M) { console.error('MOTION registry did not load'); process.exit(1); }

const errors = [];
const named = Object.keys(M.entries).filter((k) => !k.startsWith('auto:'));
const isPort = (n) => !!(M.portOf && M.portOf(n));
const counts = {
  originalEntrances: named.filter((n) => !isPort(n)).length,
  portedEntrances: named.filter(isPort).length,
  originalEmphasis: Object.keys(M.emphasis).filter((n) => !isPort(n)).length,
  portedEmphasis: Object.keys(M.emphasis).filter(isPort).length,
  originalExits: Object.keys(M.exits).filter((n) => !isPort(n)).length,
  portedExits: Object.keys(M.exits).filter(isPort).length,
  transitions: Object.keys(M.transitions).length,
  easings: Object.keys(M.ease).length,
  generated: M.comboCount,
};
const expect = {
  originalEntrances: 86, portedEntrances: 109, originalEmphasis: 12, portedEmphasis: 18,
  originalExits: 10, portedExits: 11, transitions: 8, easings: 30, generated: 100800,
};
for (const k of Object.keys(expect)) {
  if (counts[k] !== expect[k]) errors.push(`count ${k}: expected ${expect[k]}, registry has ${counts[k]}`);
}

// Every name the timeline builder can emit must resolve to a real move.
const py = fs.readFileSync(path.join(ROOT, 'tools/build_timeline.py'), 'utf8');
const block = py.slice(py.indexOf('BASE_MOVES = ['), py.indexOf('def words('));
const lists = {};
const re = /^([A-Z_]+)\s*=\s*\[([\s\S]*?)\]/gm;
let m;
while ((m = re.exec(block))) lists[m[1]] = [...m[2].matchAll(/'([A-Za-z0-9_]+)'/g)].map((x) => x[1]);
const entrancePools = ['BASE_MOVES', 'COMPOSED_MOVES', 'PORT_ANIMATE', 'PORT_MAGIC', 'PORT_VIVIFY', 'PORT_TUESDAY', 'PORT_WOAH', 'PORTED_CALM', 'HEADLINE_MOVES', 'LABEL_MOVES'];
for (const pool of entrancePools) {
  for (const n of lists[pool] || []) if (!M.entries[n]) errors.push(`${pool}: '${n}' is not a registered entrance`);
}
for (const n of lists.PORT_EMPHASIS || []) if (!M.emphasis[n]) errors.push(`PORT_EMPHASIS: '${n}' is not a registered emphasis move`);
for (const n of lists.EMPHASIS || []) if (!M.emphasis[n]) errors.push(`EMPHASIS: '${n}' is not a registered emphasis move`);
for (const n of lists.PORT_EXITS || []) if (!M.exits[n]) errors.push(`PORT_EXITS: '${n}' is not a registered exit`);
for (const n of lists.TRANSITIONS || []) if (!M.transitions[n]) errors.push(`TRANSITIONS: '${n}' is not a registered transition`);

// Every registered move must return a finite transform at u=0, 0.5 and 1.
const finite = (tf) => ['dx', 'dy', 'da', 'ds', 'alpha', 'skx', 'sky'].every((k) => Number.isFinite(tf[k]));
const probe = (bank, label) => {
  for (const [n, fn] of Object.entries(bank)) {
    for (const u of [0, 0.5, 1]) {
      let tf;
      try { tf = fn(u, { dist: 300, spin: 0.2, dir: 1, amt: 0.05 }); } catch (e) { errors.push(`${label} '${n}' threw at u=${u}: ${e.message}`); break; }
      if (!tf || !finite(tf)) { errors.push(`${label} '${n}' returned a non-finite transform at u=${u}`); break; }
    }
  }
};
probe(M.entries, 'entrance'); probe(M.emphasis, 'emphasis'); probe(M.exits, 'exit');
for (let s = 0; s < 200; s++) { const fn = M.auto(s, s % 2 === 0); if (!finite(fn(0.5, {}))) errors.push(`auto:${s} non-finite`); }

console.log(JSON.stringify(counts, null, 2));
if (errors.length) { errors.forEach((e) => console.error('ERROR', e)); process.exit(1); }
console.log(`motion registry OK: ${counts.originalEntrances + counts.portedEntrances} named entrances, ` +
  `${counts.originalEmphasis + counts.portedEmphasis} emphasis, ${counts.originalExits + counts.portedExits} exits, ` +
  `${counts.transitions} transitions, ${counts.generated.toLocaleString()} generated combinations`);
