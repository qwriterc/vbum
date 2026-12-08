// motion_registry_runtime.js — route the renderer through the combined motion registry.
//
// motion.js defines its original banks as local constants. Later files extend MOTION.entries,
// MOTION.emphasis and MOTION.exits, but the original enter/exit/emphasise runners still close over
// those original local constants. Replace the runners here so ported and composed moves are
// actually rendered instead of silently falling back to `drop` / `breathe` / `fadeOut`.
(function () {
  'use strict';
  if (!window.MOTION) return;
  const M = window.MOTION;
  const clamp = M.clamp;

  // motion_compose.js intentionally reuses M.compose as the recipe-to-function generator.
  // Therefore runtime transform combination must be local here, not M.compose(tfA, tfB).
  function mix(a, b) {
    return {
      dx: (a.dx || 0) + (b.dx || 0),
      dy: (a.dy || 0) + (b.dy || 0),
      da: (a.da || 0) + (b.da || 0),
      ds: (a.ds == null ? 1 : a.ds) * (b.ds == null ? 1 : b.ds),
      sx: (a.sx == null ? (a.ds == null ? 1 : a.ds) : a.sx) * (b.sx == null ? (b.ds == null ? 1 : b.ds) : b.sx),
      sy: (a.sy == null ? (a.ds == null ? 1 : a.ds) : a.sy) * (b.sy == null ? (b.ds == null ? 1 : b.ds) : b.sy),
      alpha: (a.alpha == null ? 1 : a.alpha) * (b.alpha == null ? 1 : b.alpha),
      skx: (a.skx || 0) + (b.skx || 0),
      sky: (a.sky || 0) + (b.sky || 0)
    };
  }
  M.combine = M.combine || mix;

  M.enter = function (spec, t) {
    const dur = spec.dur || 0.34;
    let u = clamp(((spec.steps === false ? t : M.quant(t, spec.fps || 12)) - spec.at) / dur);
    if (u <= 0) return Object.assign(M.identity(), { alpha: 0 });
    if (spec.ease && M.ease[spec.ease]) u = M.ease[spec.ease](u);
    const fn = M.resolve ? M.resolve(spec.move) : (M.entries[spec.move] || M.entries.drop);
    return fn(u, spec);
  };

  M.exit = function (spec, t) {
    const dur = spec.dur || 0.3;
    let u = clamp((t - spec.at) / dur);
    if (u <= 0) return M.identity();
    if (spec.ease && M.ease[spec.ease]) u = M.ease[spec.ease](u);
    const fn = M.exits[spec.move] || M.exits.fadeOut;
    return fn(u, spec);
  };

  M.emphasise = function (spec, t) {
    if (t < spec.from) return M.identity();
    const period = spec.period || 1.0;
    const elapsed = t - spec.from;
    if (spec.cycles && elapsed > spec.cycles * period) return M.identity();
    const fn = M.emphasis[spec.move] || M.emphasis.breathe;
    return fn((elapsed % period) / period, spec);
  };

  M.element = function (spec, t) {
    let tf = M.enter(spec, t);
    if (spec.emphasis) {
      const es = Object.assign({ from: spec.at + (spec.dur || 0.34) }, spec.emphasis);
      tf = mix(tf, M.emphasise(es, t));
    }
    if (spec.exit) tf = mix(tf, M.exit(spec.exit, t));
    return tf;
  };
})();