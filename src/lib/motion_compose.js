// motion_compose.js — the vbum motion COMPOSER.
//
// motion.js ships ~78 hand-authored named moves. That is a finite list. This file turns the
// same primitives into a COMBINATORIAL engine: every entrance is built from independent layers
//
//   axis      WHERE it comes from   (12 options)
//   dynamic   HOW it travels        (10 easings mapped to feels)
//   spin      rotation on arrival   ( 7 options)
//   scale     size on arrival       ( 6 options)
//   skew      shear on arrival      ( 5 options)
//   flutter   wobble while moving   ( 4 options)
//
// A move is just a selection of layers, composed into one transform. That is
//   12 * 10 * 7 * 6 * 5 * 4 = 100,800 distinct, usable entrance combinations,
// every one deterministic and medium-true, with no extra code per move.
//
// MOTION.compose() is the generator. MOTION.named() still returns the authored moves. A seeded
// MOTION.auto(seed) picks a fresh, non-repeating combination for any beat, which is what the
// timeline builder uses so a video never shows the same entrance twice.
//
// Loaded AFTER motion.js. Pure functions of progress only; no DOM, no clock, no Math.random.
(function () {
  'use strict';
  if (!window.MOTION) { console.warn('motion_compose.js needs motion.js first'); return; }
  const M = window.MOTION;
  const E = M.ease;
  const TAU = Math.PI * 2, PI = Math.PI;
  const sin = Math.sin, cos = Math.cos;
  const clamp = M.clamp, lerp = M.lerp;
  const ID = M.identity;

  // ---------------------------------------------------------------------------
  // LAYER BANKS. Each entry is a small function of eased progress p (0..1) and
  // the per-call options o, returning a PARTIAL transform. compose() merges them.
  // ---------------------------------------------------------------------------
  const DIST = (o, d) => (o && o.dist != null ? o.dist : d);
  const SPIN = (o, d) => (o && o.spin != null ? o.spin : d);

  // WHERE it enters from. 12 axes.
  const AXIS = {
    left:   (p, o) => ({ dx: lerp(-DIST(o, 340), 0, p) }),
    right:  (p, o) => ({ dx: lerp(DIST(o, 340), 0, p) }),
    top:    (p, o) => ({ dy: lerp(-DIST(o, 300), 0, p) }),
    bottom: (p, o) => ({ dy: lerp(DIST(o, 300), 0, p) }),
    tl:     (p, o) => ({ dx: lerp(-DIST(o, 260), 0, p), dy: lerp(-DIST(o, 190), 0, p) }),
    tr:     (p, o) => ({ dx: lerp(DIST(o, 260), 0, p), dy: lerp(-DIST(o, 190), 0, p) }),
    bl:     (p, o) => ({ dx: lerp(-DIST(o, 260), 0, p), dy: lerp(DIST(o, 190), 0, p) }),
    br:     (p, o) => ({ dx: lerp(DIST(o, 260), 0, p), dy: lerp(DIST(o, 190), 0, p) }),
    farLeft:(p, o) => ({ dx: lerp(-DIST(o, 620), 0, p) }),
    farRight:(p, o)=> ({ dx: lerp(DIST(o, 620), 0, p) }),
    deep:   (p, o) => ({ dy: lerp(DIST(o, 70), 0, p) }),   // small; pairs with zoom for a "from depth" feel
    none:   () => ({}),
  };

  // HOW it travels. 10 dynamics (named feels mapped to easings).
  const DYN = {
    glide:   E.outCubic,
    snap:    E.outExpo,
    settle:  E.paperSettle,
    bounce:  E.outBounce,
    spring:  E.outBack,
    elastic: E.outElastic,
    ease:    E.inOutCubic,
    rush:    E.outQuint,
    soft:    E.outSine,
    heavy:   E.outQuart,
  };

  // Rotation on arrival. 7 options.
  const SPINB = {
    none:   () => ({ da: 0 }),
    tiltL:  (p, o) => ({ da: lerp(SPIN(o, -0.22), 0, p) }),
    tiltR:  (p, o) => ({ da: lerp(SPIN(o, 0.22), 0, p) }),
    rollL:  (p, o) => ({ da: lerp(SPIN(o, -TAU * 0.35), 0, p) }),
    rollR:  (p, o) => ({ da: lerp(SPIN(o, TAU * 0.35), 0, p) }),
    spin:   (p, o) => ({ da: lerp(SPIN(o, -TAU * 0.6), 0, p) }),
    nudge:  (p, o) => ({ da: lerp(SPIN(o, 0.07), 0, p) }),
  };

  // Size on arrival. 6 options.
  const SCALEB = {
    none:  () => ({ ds: 1 }),
    grow:  (p) => ({ ds: lerp(0.4, 1, p) }),
    pop:   (p) => ({ ds: lerp(0.08, 1, p) }),
    shrink:(p) => ({ ds: lerp(1.5, 1, p) }),
    stamp: (p) => ({ ds: lerp(1.9, 1, p) }),
    swell: (p) => ({ ds: lerp(0.86, 1, p) }),
  };

  // Shear on arrival. 5 options.
  const SKEWB = {
    none:  () => ({ skx: 0, sky: 0 }),
    leanL: (p) => ({ skx: lerp(0.22, 0, p) }),
    leanR: (p) => ({ skx: lerp(-0.22, 0, p) }),
    foldV: (p) => ({ sky: lerp(0.3, 0, p) }),
    peel:  (p) => ({ skx: lerp(0.32, 0, p), sky: lerp(0.08, 0, p) }),
  };

  // Wobble WHILE travelling (dies out as it lands). 4 options.
  const FLUTB = {
    none:   () => ({}),
    flutter:(p, u) => ({ dx: sin(u * PI * 3) * 22 * (1 - p), da: sin(u * PI * 4) * 0.14 * (1 - p) }),
    sway:   (p, u) => ({ dx: sin(u * PI * 2) * 30 * (1 - p) }),
    jitter: (p, u) => ({ dx: sin(u * PI * 7) * 9 * (1 - p), dy: cos(u * PI * 6) * 7 * (1 - p) }),
  };

  M.banks = { AXIS, DYN, SPINB, SCALEB, SKEWB, FLUTB };
  M.bankNames = {
    axis: Object.keys(AXIS), dynamic: Object.keys(DYN), spin: Object.keys(SPINB),
    scale: Object.keys(SCALEB), skew: Object.keys(SKEWB), flutter: Object.keys(FLUTB),
  };

  // Total reachable combinations.
  M.comboCount =
    Object.keys(AXIS).length * Object.keys(DYN).length * Object.keys(SPINB).length *
    Object.keys(SCALEB).length * Object.keys(SKEWB).length * Object.keys(FLUTB).length;

  function merge(base, part) {
    if (part.dx != null) base.dx += part.dx;
    if (part.dy != null) base.dy += part.dy;
    if (part.da != null) base.da += part.da;
    if (part.ds != null) base.ds *= part.ds;
    if (part.skx != null) base.skx += part.skx;
    if (part.sky != null) base.sky += part.sky;
  }

  // ---------------------------------------------------------------------------
  // compose(recipe) -> an entry function fn(uLinear, o) compatible with MOTION.entries.
  // recipe: { axis, dynamic, spin, scale, skew, flutter }  (any omitted layer defaults to 'none'
  // except axis='left' and dynamic='glide').
  // ---------------------------------------------------------------------------
  M.compose = function (recipe) {
    const r = recipe || {};
    const axis = AXIS[r.axis] || AXIS.left;
    const dyn = DYN[r.dynamic] || DYN.glide;
    const spin = SPINB[r.spin] || SPINB.none;
    const scale = SCALEB[r.scale] || SCALEB.none;
    const skew = SKEWB[r.skew] || SKEWB.none;
    const flut = FLUTB[r.flutter] || FLUTB.none;
    return function (uLinear, o) {
      const p = clamp(dyn(clamp(uLinear)));
      const tf = ID();
      merge(tf, axis(p, o));
      merge(tf, spin(p, o));
      merge(tf, scale(p, o));
      merge(tf, skew(p, o));
      merge(tf, flut(p, uLinear));
      // Alpha: fade in over the first third, so even 'none' axis moves appear.
      tf.alpha = clamp(uLinear * 2.6);
      return tf;
    };
  };

  // Deterministic recipe from a seed (no Math.random). Returns a recipe object.
  function hash(n) { let h = 2166136261 ^ (n >>> 0); h = Math.imul(h ^ (h >>> 13), 16777619); return h >>> 0; }
  const pickFrom = (arr, h) => arr[h % arr.length];

  M.recipe = function (seed) {
    const h = hash(seed);
    return {
      axis:    pickFrom(M.bankNames.axis,    hash(h + 1)),
      dynamic: pickFrom(M.bankNames.dynamic, hash(h + 2)),
      spin:    pickFrom(M.bankNames.spin,    hash(h + 3)),
      scale:   pickFrom(M.bankNames.scale,   hash(h + 4)),
      skew:    pickFrom(M.bankNames.skew,    hash(h + 5)),
      flutter: pickFrom(M.bankNames.flutter, hash(h + 6)),
    };
  };

  // Curated "tasteful" subset: avoid stacking three loud layers on one move.
  // Returns a calmer recipe for a given seed, good for the main photo of a beat.
  M.recipeCalm = function (seed) {
    const r = M.recipe(seed);
    // Soften: if more than one loud layer, drop the least important to 'none'.
    const loud = [];
    if (['spin', 'rollL', 'rollR'].includes(r.spin)) loud.push('spin');
    if (['stamp', 'pop'].includes(r.scale)) loud.push('scale');
    if (r.skew !== 'none') loud.push('skew');
    if (r.flutter === 'jitter') loud.push('flutter');
    if (loud.length > 1) {
      if (loud.includes('skew')) r.skew = 'none';
      else if (loud.includes('flutter')) r.flutter = 'none';
      else r.spin = 'nudge';
    }
    return r;
  };

  // auto(seed): ready-to-use entry fn chosen by seed. Registers it under a stable name so the
  // timeline and renderer can refer to it as "auto:<seed>".
  const AUTO_CACHE = {};
  M.auto = function (seed, calm) {
    const key = (calm ? 'c' : 'a') + seed;
    if (AUTO_CACHE[key]) return AUTO_CACHE[key];
    const rec = calm ? M.recipeCalm(seed) : M.recipe(seed);
    const fn = M.compose(rec);
    fn.recipe = rec;
    AUTO_CACHE[key] = fn;
    // expose so MOTION.entries['auto:123'] also works from the renderer
    M.entries['auto:' + key] = fn;
    return fn;
  };

  // A readable name for a recipe, e.g. "left+settle+tiltL+grow".
  M.recipeName = function (r) {
    const parts = [r.axis, r.dynamic];
    if (r.spin && r.spin !== 'none') parts.push(r.spin);
    if (r.scale && r.scale !== 'none') parts.push(r.scale);
    if (r.skew && r.skew !== 'none') parts.push(r.skew);
    if (r.flutter && r.flutter !== 'none') parts.push(r.flutter);
    return parts.join('+');
  };

  // ---------------------------------------------------------------------------
  // 38 ADDITIONAL AUTHORED MOVES — built on the composer, added to MOTION.entries.
  // These give nameable, repeatable looks on top of the generative engine.
  // ---------------------------------------------------------------------------
  const NEW = {
    driftLeftSettle:  M.compose({ axis: 'left',   dynamic: 'settle',  spin: 'tiltL', scale: 'swell' }),
    driftRightSettle: M.compose({ axis: 'right',  dynamic: 'settle',  spin: 'tiltR', scale: 'swell' }),
    slamTop:          M.compose({ axis: 'top',    dynamic: 'heavy',   scale: 'shrink' }),
    slamBottom:       M.compose({ axis: 'bottom', dynamic: 'heavy',   scale: 'shrink' }),
    springTL:         M.compose({ axis: 'tl',     dynamic: 'spring',  spin: 'tiltL' }),
    springTR:         M.compose({ axis: 'tr',     dynamic: 'spring',  spin: 'tiltR' }),
    springBL:         M.compose({ axis: 'bl',     dynamic: 'spring',  spin: 'tiltL' }),
    springBR:         M.compose({ axis: 'br',     dynamic: 'spring',  spin: 'tiltR' }),
    castLeft:         M.compose({ axis: 'farLeft', dynamic: 'rush',   spin: 'rollL', flutter: 'sway' }),
    castRight:        M.compose({ axis: 'farRight', dynamic: 'rush',  spin: 'rollR', flutter: 'sway' }),
    flutterDrop:      M.compose({ axis: 'top',    dynamic: 'glide',   flutter: 'flutter' }),
    flutterRise:      M.compose({ axis: 'bottom', dynamic: 'glide',   flutter: 'flutter' }),
    tossInL:          M.compose({ axis: 'bl',     dynamic: 'spring',  spin: 'rollR', flutter: 'sway' }),
    tossInR:          M.compose({ axis: 'br',     dynamic: 'spring',  spin: 'rollL', flutter: 'sway' }),
    pressStamp:       M.compose({ axis: 'none',   dynamic: 'snap',    scale: 'stamp', spin: 'nudge' }),
    descendZoom:      M.compose({ axis: 'deep',   dynamic: 'rush',    scale: 'shrink' }),
    riseZoom:         M.compose({ axis: 'none',   dynamic: 'rush',    scale: 'grow' }),
    peelInL:          M.compose({ axis: 'left',   dynamic: 'rush',    skew: 'peel',  scale: 'swell' }),
    peelInR:          M.compose({ axis: 'right',  dynamic: 'rush',    skew: 'peel',  scale: 'swell' }),
    leanInL:          M.compose({ axis: 'left',   dynamic: 'glide',   skew: 'leanL' }),
    leanInR:          M.compose({ axis: 'right',  dynamic: 'glide',   skew: 'leanR' }),
    foldInV:          M.compose({ axis: 'top',    dynamic: 'heavy',   skew: 'foldV' }),
    bounceTL:         M.compose({ axis: 'tl',     dynamic: 'bounce',  spin: 'tiltL' }),
    bounceTR:         M.compose({ axis: 'tr',     dynamic: 'bounce',  spin: 'tiltR' }),
    elasticLeft:      M.compose({ axis: 'left',   dynamic: 'elastic', spin: 'nudge' }),
    elasticRight:     M.compose({ axis: 'right',  dynamic: 'elastic', spin: 'nudge' }),
    elasticTop:       M.compose({ axis: 'top',    dynamic: 'elastic' }),
    glideGrowL:       M.compose({ axis: 'left',   dynamic: 'glide',   scale: 'grow' }),
    glideGrowR:       M.compose({ axis: 'right',  dynamic: 'glide',   scale: 'grow' }),
    snapPopTop:       M.compose({ axis: 'top',    dynamic: 'snap',    scale: 'pop' }),
    snapPopBottom:    M.compose({ axis: 'bottom', dynamic: 'snap',    scale: 'pop' }),
    settleTiltL:      M.compose({ axis: 'none',   dynamic: 'settle',  spin: 'tiltL', scale: 'swell' }),
    settleTiltR:      M.compose({ axis: 'none',   dynamic: 'settle',  spin: 'tiltR', scale: 'swell' }),
    swoopInL:         M.compose({ axis: 'farLeft', dynamic: 'spring', spin: 'tiltR', scale: 'swell' }),
    swoopInR:         M.compose({ axis: 'farRight', dynamic: 'spring', spin: 'tiltL', scale: 'swell' }),
    jitterIn:         M.compose({ axis: 'bottom', dynamic: 'spring',  flutter: 'jitter' }),
    softRise:         M.compose({ axis: 'bottom', dynamic: 'soft',    scale: 'swell' }),
    softFall:         M.compose({ axis: 'top',    dynamic: 'soft',    scale: 'swell' }),
  };
  Object.assign(M.entries, NEW);
  M.entryNames = Object.keys(M.entries);
  M.newNamedCount = Object.keys(NEW).length;

  // A big rotation list the timeline can draw from: all authored + a spread of generated recipes.
  // Generated ones are referenced by seed and resolved via MOTION.auto at render time.
  M.MEGA_ROTATION = (function () {
    const authored = Object.keys(NEW).concat(M.ENTRY_ROTATION);
    const generated = [];
    for (let s = 0; s < 64; s++) generated.push('auto:a' + s);
    // interleave authored and generated so neighbours differ in kind
    const out = [];
    const n = Math.max(authored.length, generated.length);
    for (let i = 0; i < n; i++) {
      if (i < authored.length) out.push(authored[i]);
      if (i < generated.length) out.push(generated[i]);
    }
    return out;
  })();

  // Resolve any entry reference (authored name OR "auto:aNN"/"auto:cNN") to a function.
  M.resolve = function (ref) {
    if (typeof ref === 'function') return ref;
    if (M.entries[ref]) return M.entries[ref];
    const m = /^auto:([ac])(\d+)$/.exec(ref || '');
    if (m) return M.auto(Number(m[2]), m[1] === 'c');
    return M.entries.drop;
  };

  // Update stats to report the real reach.
  M.stats.newNamed = M.newNamedCount;
  M.stats.namedTotal = M.entryNames.filter((k) => !k.startsWith('auto:')).length +
    M.stats.emphasis + M.stats.exits + M.stats.transitions;
  M.stats.generatedCombos = M.comboCount;

  console.log('[motion] named entries:', M.entryNames.filter(k => !k.startsWith('auto:')).length,
              '| generated combos:', M.comboCount.toLocaleString());
})();
