#!/usr/bin/env node
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const sandbox = { console, Math, Object, Array, Number, String, JSON, RegExp, Error, Uint8Array, performance: { now: () => 0 } };
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

for (const f of ['harness.js', 'motion.js', 'motion_compose.js', 'motion_ports.js', 'motion_ports_normalize.js', 'motion_registry_runtime.js']) {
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

const py = fs.readFileSync(path.join(ROOT, 'tools/build_timeline.py'), 'utf8');
const block = py.slice(py.indexOf('BASE_MOVES = ['), py.indexOf('def words('));
const lists = {};
const re = /^([A-Z_]+)\s*=\s*\[([\s\S]*?)\]/gm;
let m;
while ((m = re.exec(block))) lists[m[1]] = [...m[2].matchAll(/'([A-Za-z0-9_]+)'/g)].map((x) => x[1]);
const entrancePools = ['BASE_MOVES', 'COMPOSED_MOVES', 'PORT_ANIMATE', 'PORT_MAGIC', 'PORT_VIVIFY', 'PORT_TUESDAY', 'PORT_WOAH', 'PORTED_CALM', 'HEADLINE_MOVES', 'LABEL_MOVES'];
for (const pool of entrancePools) for (const n of lists[pool] || []) if (!M.entries[n]) errors.push(`${pool}: '${n}' is not a registered entrance`);
for (const n of lists.PORT_EMPHASIS || []) if (!M.emphasis[n]) errors.push(`PORT_EMPHASIS: '${n}' is not a registered emphasis move`);
for (const n of lists.EMPHASIS || []) if (!M.emphasis[n]) errors.push(`EMPHASIS: '${n}' is not a registered emphasis move`);
for (const n of lists.PORT_EXITS || []) if (!M.exits[n]) errors.push(`PORT_EXITS: '${n}' is not a registered exit`);
for (const n of lists.TRANSITIONS || []) if (!M.transitions[n]) errors.push(`TRANSITIONS: '${n}' is not a registered transition`);

const finite = (tf) => tf && ['dx', 'dy', 'da', 'ds', 'alpha', 'skx', 'sky'].every((k) => Number.isFinite(tf[k]));
const probe = (bank, label) => {
  for (const [n, fn] of Object.entries(bank)) {
    for (const u of [0, 0.5, 1]) {
      let tf;
      try { tf = fn(u, { dist: 300, spin: 0.2, dir: 1, amt: 0.05 }); } catch (e) { errors.push(`${label} '${n}' threw at u=${u}: ${e.message}`); break; }
      if (!finite(tf)) { errors.push(`${label} '${n}' returned a non-finite transform at u=${u}`); break; }
    }
  }
};
probe(M.entries, 'entrance'); probe(M.emphasis, 'emphasis'); probe(M.exits, 'exit');
for (let s = 0; s < 200; s++) { const fn = M.auto(s, s % 2 === 0); if (!finite(fn(0.5, {}))) errors.push(`auto:${s} non-finite`); }

// Runtime path used by explainer.js: entry + emphasis + exit composition.
for (const spec of [
  { move: 'acFadeInUp', at: 0, dur: 0.4, emphasis: { move: 'acPulse', period: 1, amt: 0.02, cycles: 2 } },
  { move: 'auto:c42', at: 0, dur: 0.4, emphasis: { move: 'driftFloat', period: 1, amt: 3 }, exit: { move: 'acFadeOut', at: 0.6, dur: 0.3 } },
  { move: 'tdStampInSwing', at: 0, dur: 0.4, emphasis: { move: 'whPendulum', period: 1, amt: 0.02 } }
]) {
  for (const t of [0, 0.2, 0.5, 0.8]) if (!finite(M.element(spec, t))) errors.push(`M.element failed for ${spec.move} at t=${t}`);
}

console.log(JSON.stringify(counts, null, 2));
if (errors.length) { errors.forEach((e) => console.error('ERROR', e)); process.exit(1); }
console.log(`motion registry OK: ${counts.originalEntrances + counts.portedEntrances} named entrances, ` +
  `${counts.originalEmphasis + counts.portedEmphasis} emphasis, ${counts.originalExits + counts.portedExits} exits, ` +
  `${counts.transitions} transitions, ${counts.generated.toLocaleString()} generated combinations`);
