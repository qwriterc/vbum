#!/usr/bin/env node
'use strict';
// Motion registry check. Exit 1 only on REAL faults (a move throws or returns NaN/Infinity).
// Count drift and names referenced by build_timeline.py that are not registered are WARNINGS,
// printed in full so they can be fixed, but they never block a render (the runtime falls back
// to a safe move for unknown names).
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const ROOT = path.resolve(__dirname, '..');
const sandbox = { console, Math, Object, Array, Number, String, JSON, RegExp, Error, Uint8Array, performance: { now: () => 0 } };
sandbox.window = sandbox; sandbox.globalThis = sandbox; vm.createContext(sandbox);
const LIBS = ['harness.js', 'motion.js', 'motion_compose.js', 'motion_ports.js', 'motion_ports_normalize.js', 'motion_registry_runtime.js'];
const errors = [], warnings = [];
for (const f of LIBS) {
  const p = path.join(ROOT, 'src/lib', f);
  if (!fs.existsSync(p)) { errors.push(`missing src/lib/${f}`); continue; }
  try { vm.runInContext(fs.readFileSync(p, 'utf8'), sandbox, { filename: f }); }
  catch (e) { errors.push(`${f} failed to load: ${e.message}`); }
}
const M = sandbox.MOTION;
if (!M || !M.entries) { errors.forEach(e => console.error('ERROR', e)); console.error('ERROR MOTION registry did not load'); process.exit(1); }

const isPort = (n) => Boolean(M.portOf && M.portOf(n));
const entryNames = Object.keys(M.entries).filter(n => !n.startsWith('auto:'));
const counts = {
  originalEntrances: entryNames.filter(n => !isPort(n)).length,
  portedEntrances: entryNames.filter(isPort).length,
  originalEmphasis: Object.keys(M.emphasis || {}).filter(n => !isPort(n)).length,
  portedEmphasis: Object.keys(M.emphasis || {}).filter(isPort).length,
  originalExits: Object.keys(M.exits || {}).filter(n => !isPort(n)).length,
  portedExits: Object.keys(M.exits || {}).filter(isPort).length,
  transitions: Object.keys(M.transitions || {}).length,
  easings: Object.keys(M.ease || {}).length,
  generated: M.comboCount || 0
};
const expected = { originalEntrances: 86, portedEntrances: 109, originalEmphasis: 12, portedEmphasis: 18, originalExits: 10, portedExits: 11, transitions: 8, easings: 32, generated: 100800 };
for (const [k, want] of Object.entries(expected)) if (counts[k] !== want) warnings.push(`count ${k}: documented ${want}, registry has ${counts[k]}`);

// Names build_timeline.py may emit must exist in the registry (otherwise the renderer falls back silently).
try {
  const py = fs.readFileSync(path.join(ROOT, 'tools/build_timeline.py'), 'utf8');
  const lists = {}; const rx = /^([A-Z_]+)\s*=\s*\[([\s\S]*?)\]/gm; let m;
  while ((m = rx.exec(py))) lists[m[1]] = [...m[2].matchAll(/'([A-Za-z0-9_:]+)'/g)].map(x => x[1]);
  const bankFor = (name) => /EMPHASIS/.test(name) ? M.emphasis : /EXIT/.test(name) ? M.exits : /TRANSITION/.test(name) ? M.transitions : M.entries;
  for (const [listName, names] of Object.entries(lists)) {
    if (!/MOVES|PORT_|EMPHASIS|EXITS|TRANSITIONS|ROTATION/.test(listName)) continue;
    const bank = bankFor(listName) || {};
    for (const n of names) if (!n.startsWith('auto:') && !bank[n]) warnings.push(`${listName}: '${n}' is not registered, renderer will fall back`);
  }
} catch (e) { warnings.push(`could not scan build_timeline.py: ${e.message}`); }

function valid(tf) {
  if (!tf || typeof tf !== 'object') return false;
  return ['dx', 'dy', 'da', 'ds', 'sx', 'sy', 'alpha', 'skx', 'sky'].every(k => tf[k] == null || Number.isFinite(tf[k]));
}
function probe(bank, label) {
  for (const [name, fn] of Object.entries(bank || {})) {
    if (typeof fn !== 'function') { errors.push(`${label} ${name}: not a function`); continue; }
    for (const u of [0, 0.25, 0.5, 0.75, 1]) {
      try { if (!valid(fn(u, { dist: 300, spin: 0.2, dir: 1, amt: 0.05 }))) errors.push(`${label} ${name}: NaN/Infinity at u=${u}`); }
      catch (e) { errors.push(`${label} ${name}: throws ${e.message}`); break; }
    }
  }
}
probe(M.entries, 'entrance'); probe(M.emphasis, 'emphasis'); probe(M.exits, 'exit');
if (typeof M.auto === 'function') {
  for (let s = 0; s < 200; s++) {
    try { const fn = M.auto(s, s % 2 === 0); if (typeof fn !== 'function' || !valid(fn(0.5, {}))) errors.push(`generated ${s}: invalid`); }
    catch (e) { errors.push(`generated ${s}: ${e.message}`); }
  }
}
if (typeof M.element === 'function') {
  const specs = [
    { move: 'slideLeft', at: 0, dur: 0.4, emphasis: { move: 'driftFloat', period: 1, amt: 3 }, exit: { move: 'fadeOut', at: 0.6, dur: 0.3 } },
    { move: entryNames.find(isPort) || 'drop', at: 0, dur: 0.4 },
    { move: 'auto:c42', at: 0, dur: 0.4 }
  ];
  for (const spec of specs) for (const t of [0, 0.2, 0.5, 0.8]) {
    try { if (!valid(M.element(spec, t))) errors.push(`runtime ${spec.move}: invalid at t=${t}`); }
    catch (e) { errors.push(`runtime ${spec.move}: ${e.message}`); }
  }
}

console.log(JSON.stringify(counts, null, 2));
warnings.forEach(w => console.warn('WARN', w));
if (errors.length) { errors.forEach(e => console.error('ERROR', e)); process.exit(1); }
console.log(`motion registry OK: ${counts.originalEntrances + counts.portedEntrances} entrances, ${counts.originalEmphasis + counts.portedEmphasis} emphasis, ${counts.originalExits + counts.portedExits} exits, ${counts.transitions} transitions, ${counts.easings} easings, ${counts.generated.toLocaleString()} generated${warnings.length ? ` (${warnings.length} warnings)` : ''}`);
