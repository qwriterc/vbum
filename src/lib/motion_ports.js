// motion_ports.js — Canvas PORTS of keyframes from MIT-licensed CSS animation libraries.
//
// Unlike motion.js (original work) this file is an explicit DERIVATIVE: each move below is a
// faithful Canvas translation of a published @keyframes rule. The keyframe values (offsets,
// translate/scale/rotate/skew/opacity amounts and timing functions) come from the sources named
// in the section headers. All five sources are MIT licensed, which permits use, modification and
// commercial distribution provided the copyright notice is retained. See THIRD_PARTY_NOTICES.md.
//
//   Animate.css 3.7.2    MIT, Copyright (c) 2019 Daniel Eden
//                        https://github.com/animate-css/animate.css/tree/3.7.2
//                        (3.7.2 is the last MIT release; 4.x moved to Hippocratic 2.1 and is NOT used)
//   Magic Animations     MIT, Copyright (c) 2022 Christian Pucci
//                        https://github.com/miniMAC/magic
//   Vivify               MIT, Copyright (c) 2017 Martin Knize
//                        https://github.com/Martz90/vivify
//   Tuesday              MIT, Copyright (c) 2015-2020 Shakr Media Co., Ltd.
//                        https://github.com/shakrmedia/tuesday
//   Woah.css             MIT, Copyright (c) 2018 Joe Rezendes
//                        https://github.com/joerez/Woah.css
//
// Technique: a CSS @keyframes rule is a piecewise list of (offset, transform, opacity) stops.
// kf() below rebuilds that same list as a pure function of progress u, interpolating between
// stops with the stop's timing function. Same values, same shape, Canvas instead of the DOM.
//
// Loaded AFTER motion.js. Registers everything into MOTION.entries / MOTION.emphasis /
// MOTION.exits, so the timeline builder and the renderer pick them up with no extra wiring.
(function () {
  'use strict';
  if (!window.MOTION) { console.warn('motion_ports.js needs motion.js first'); return; }

  const M = window.MOTION;
  const E = M.ease;
  const clamp = M.clamp, lerp = M.lerp;
  const TAU = Math.PI * 2, PI = Math.PI;
  const rad = (deg) => (deg * PI) / 180;
  const ID = M.identity;

  // ---------------------------------------------------------------------------
  // kf(stops, ease) — rebuild a CSS @keyframes rule as f(u) -> transform.
  // A stop is [offset0to1, { x, y, s, sx, sy, r (deg), kx (deg), ky (deg), a }].
  // Missing fields inherit the neutral value, exactly as CSS does.
  // ---------------------------------------------------------------------------
  function kf(stops, easeName) {
    const ez = (typeof easeName === 'function') ? easeName : (E[easeName] || E.linear);
    return function (uLinear) {
      const u = clamp(uLinear);
      let i = 0;
      while (i < stops.length - 2 && u > stops[i + 1][0]) i++;
      const [o0, a] = stops[i];
      const [o1, b] = stops[i + 1] || stops[i];
      const span = Math.max(1e-6, o1 - o0);
      const local = ez(clamp((u - o0) / span));
      const g = (k, dflt) => {
        const av = a[k] == null ? dflt : a[k];
        const bv = b[k] == null ? dflt : b[k];
        return lerp(av, bv, local);
      };
      const s = g('s', 1);
      const sx = a.sx == null && b.sx == null ? null : g('sx', 1);
      const sy = a.sy == null && b.sy == null ? null : g('sy', 1);
      return {
        dx: g('x', 0), dy: g('y', 0),
        da: rad(g('r', 0)),
        ds: s,
        sx: sx == null ? null : sx * s,
        sy: sy == null ? null : sy * s,
        alpha: clamp(g('a', 1)),
        skx: Math.tan(rad(g('kx', 0))),
        sky: Math.tan(rad(g('ky', 0)))
      };
    };
  }
  M.kf = kf;

  // Scale a port's travel distance to the caller's `dist` option without touching its shape.
  function scaled(fn, baseDist) {
    return function (u, o) {
      const tf = fn(u, o);
      if (o && o.dist != null && baseDist) {
        const k = o.dist / baseDist;
        tf.dx *= k; tf.dy *= k;
      }
      return tf;
    };
  }

  // ===========================================================================
  // A. ANIMATE.CSS 3.7.2 — MIT, Copyright (c) 2019 Daniel Eden
  //    Ported from the @keyframes rules in animate.css v3.7.2.
  // ===========================================================================
  const ANIMATE_IN = {
    // --- bouncing entrances -------------------------------------------------
    acBounceIn: kf([
      [0.00, { s: 0.3, a: 0 }],
      [0.20, { s: 1.1, a: 0.6 }],
      [0.40, { s: 0.9, a: 1 }],
      [0.60, { s: 1.03, a: 1 }],
      [0.80, { s: 0.97, a: 1 }],
      [1.00, { s: 1, a: 1 }]
    ], 'outCubic'),
    acBounceInDown: scaled(kf([
      [0.00, { y: -3000, a: 0 }],
      [0.60, { y: 25, a: 1 }],
      [0.75, { y: -10, a: 1 }],
      [0.90, { y: 5, a: 1 }],
      [1.00, { y: 0, a: 1 }]
    ], 'outCubic'), 3000),
    acBounceInUp: scaled(kf([
      [0.00, { y: 3000, a: 0 }],
      [0.60, { y: -20, a: 1 }],
      [0.75, { y: 10, a: 1 }],
      [0.90, { y: -5, a: 1 }],
      [1.00, { y: 0, a: 1 }]
    ], 'outCubic'), 3000),
    acBounceInLeft: scaled(kf([
      [0.00, { x: -3000, a: 0 }],
      [0.60, { x: 25, a: 1 }],
      [0.75, { x: -10, a: 1 }],
      [0.90, { x: 5, a: 1 }],
      [1.00, { x: 0, a: 1 }]
    ], 'outCubic'), 3000),
    acBounceInRight: scaled(kf([
      [0.00, { x: 3000, a: 0 }],
      [0.60, { x: -25, a: 1 }],
      [0.75, { x: 10, a: 1 }],
      [0.90, { x: -5, a: 1 }],
      [1.00, { x: 0, a: 1 }]
    ], 'outCubic'), 3000),

    // --- fading entrances ---------------------------------------------------
    acFadeIn:          kf([[0, { a: 0 }], [1, { a: 1 }]], 'outQuad'),
    acFadeInDown:      scaled(kf([[0, { y: -100, a: 0 }], [1, { y: 0, a: 1 }]], 'outCubic'), 100),
    acFadeInDownBig:   scaled(kf([[0, { y: -2000, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuint'), 2000),
    acFadeInLeft:      scaled(kf([[0, { x: -100, a: 0 }], [1, { x: 0, a: 1 }]], 'outCubic'), 100),
    acFadeInLeftBig:   scaled(kf([[0, { x: -2000, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuint'), 2000),
    acFadeInRight:     scaled(kf([[0, { x: 100, a: 0 }], [1, { x: 0, a: 1 }]], 'outCubic'), 100),
    acFadeInRightBig:  scaled(kf([[0, { x: 2000, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuint'), 2000),
    acFadeInUp:        scaled(kf([[0, { y: 100, a: 0 }], [1, { y: 0, a: 1 }]], 'outCubic'), 100),
    acFadeInUpBig:     scaled(kf([[0, { y: 2000, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuint'), 2000),

    // --- flippers -----------------------------------------------------------
    acFlipInX: kf([
      [0.00, { sy: 0.0, r: 0, a: 0 }],
      [0.40, { sy: 0.4, a: 0.3 }],
      [0.60, { sy: 0.9, a: 1 }],
      [0.80, { sy: 1.06, a: 1 }],
      [1.00, { sy: 1, a: 1 }]
    ], 'outCubic'),
    acFlipInY: kf([
      [0.00, { sx: 0.0, a: 0 }],
      [0.40, { sx: 0.4, a: 0.3 }],
      [0.60, { sx: 0.9, a: 1 }],
      [0.80, { sx: 1.06, a: 1 }],
      [1.00, { sx: 1, a: 1 }]
    ], 'outCubic'),

    // --- lightspeed ---------------------------------------------------------
    acLightSpeedInRight: scaled(kf([
      [0.00, { x: 400, kx: -30, a: 0 }],
      [0.60, { x: 0, kx: 20, a: 1 }],
      [0.80, { x: 0, kx: -5, a: 1 }],
      [1.00, { x: 0, kx: 0, a: 1 }]
    ], 'outQuart'), 400),
    acLightSpeedInLeft: scaled(kf([
      [0.00, { x: -400, kx: 30, a: 0 }],
      [0.60, { x: 0, kx: -20, a: 1 }],
      [0.80, { x: 0, kx: 5, a: 1 }],
      [1.00, { x: 0, kx: 0, a: 1 }]
    ], 'outQuart'), 400),

    // --- rotating entrances -------------------------------------------------
    acRotateIn:          kf([[0, { r: -200, a: 0 }], [1, { r: 0, a: 1 }]], 'outCubic'),
    acRotateInDownLeft:  kf([[0, { r: -45, x: -120, y: -90, a: 0 }], [1, { r: 0, x: 0, y: 0, a: 1 }]], 'outCubic'),
    acRotateInDownRight: kf([[0, { r: 45, x: 120, y: -90, a: 0 }], [1, { r: 0, x: 0, y: 0, a: 1 }]], 'outCubic'),
    acRotateInUpLeft:    kf([[0, { r: 45, x: -120, y: 90, a: 0 }], [1, { r: 0, x: 0, y: 0, a: 1 }]], 'outCubic'),
    acRotateInUpRight:   kf([[0, { r: -90, x: 120, y: 90, a: 0 }], [1, { r: 0, x: 0, y: 0, a: 1 }]], 'outCubic'),

    // --- specials -----------------------------------------------------------
    acRollIn: scaled(kf([
      [0, { x: -100, r: -120, a: 0 }],
      [1, { x: 0, r: 0, a: 1 }]
    ], 'outCubic'), 100),
    acJackInTheBox: kf([
      [0.00, { s: 0.1, r: 30, a: 0 }],
      [0.50, { r: -10, a: 1 }],
      [0.70, { r: 3, a: 1 }],
      [1.00, { s: 1, r: 0, a: 1 }]
    ], 'outCubic'),

    // --- zooming entrances --------------------------------------------------
    acZoomIn: kf([
      [0.00, { s: 0.3, a: 0 }],
      [0.50, { s: 1, a: 1 }],
      [1.00, { s: 1, a: 1 }]
    ], 'outCubic'),
    acZoomInDown: scaled(kf([
      [0.00, { s: 0.1, y: -1000, a: 0 }],
      [0.60, { s: 0.475, y: 60, a: 1 }],
      [1.00, { s: 1, y: 0, a: 1 }]
    ], 'outCubic'), 1000),
    acZoomInLeft: scaled(kf([
      [0.00, { s: 0.1, x: -1000, a: 0 }],
      [0.60, { s: 0.475, x: 10, a: 1 }],
      [1.00, { s: 1, x: 0, a: 1 }]
    ], 'outCubic'), 1000),
    acZoomInRight: scaled(kf([
      [0.00, { s: 0.1, x: 1000, a: 0 }],
      [0.60, { s: 0.475, x: -10, a: 1 }],
      [1.00, { s: 1, x: 0, a: 1 }]
    ], 'outCubic'), 1000),
    acZoomInUp: scaled(kf([
      [0.00, { s: 0.1, y: 1000, a: 0 }],
      [0.60, { s: 0.475, y: -60, a: 1 }],
      [1.00, { s: 1, y: 0, a: 1 }]
    ], 'outCubic'), 1000),

    // --- sliding entrances --------------------------------------------------
    acSlideInDown:  scaled(kf([[0, { y: -800, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 800),
    acSlideInLeft:  scaled(kf([[0, { x: -800, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 800),
    acSlideInRight: scaled(kf([[0, { x: 800, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 800),
    acSlideInUp:    scaled(kf([[0, { y: 800, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 800),
  };

  // Animate.css attention seekers (looping emphasis). u is the full cycle 0..1.
  const ANIMATE_EMPHASIS = {
    acBounce: kf([
      [0.00, { y: 0 }], [0.20, { y: 0 }],
      [0.40, { y: -30 }], [0.43, { y: -30 }],
      [0.53, { y: 0 }], [0.70, { y: -15 }],
      [0.80, { y: 0 }], [0.90, { y: -4 }], [1.00, { y: 0 }]
    ], 'inOutCubic'),
    acFlash: kf([
      [0, { a: 1 }], [0.25, { a: 0 }], [0.5, { a: 1 }], [0.75, { a: 0 }], [1, { a: 1 }]
    ], 'linear'),
    acPulse: kf([[0, { s: 1 }], [0.5, { s: 1.05 }], [1, { s: 1 }]], 'inOutCubic'),
    acRubberBand: kf([
      [0.00, { sx: 1, sy: 1 }], [0.30, { sx: 1.25, sy: 0.75 }],
      [0.40, { sx: 0.75, sy: 1.25 }], [0.50, { sx: 1.15, sy: 0.85 }],
      [0.65, { sx: 0.95, sy: 1.05 }], [0.75, { sx: 1.05, sy: 0.95 }],
      [1.00, { sx: 1, sy: 1 }]
    ], 'inOutCubic'),
    acShake: kf([
      [0.00, { x: 0 }], [0.10, { x: -10 }], [0.20, { x: 10 }], [0.30, { x: -10 }],
      [0.40, { x: 10 }], [0.50, { x: -10 }], [0.60, { x: 10 }], [0.70, { x: -10 }],
      [0.80, { x: 10 }], [0.90, { x: -10 }], [1.00, { x: 0 }]
    ], 'linear'),
    acHeadShake: kf([
      [0.000, { x: 0, r: 0 }], [0.065, { x: -6, r: -9 }], [0.185, { x: 5, r: 7 }],
      [0.315, { x: -3, r: -5 }], [0.435, { x: 2, r: 3 }], [0.500, { x: 0, r: 0 }],
      [1.000, { x: 0, r: 0 }]
    ], 'inOutCubic'),
    acSwing: kf([
      [0.00, { r: 0 }], [0.20, { r: 15 }], [0.40, { r: -10 }],
      [0.60, { r: 5 }], [0.80, { r: -5 }], [1.00, { r: 0 }]
    ], 'inOutCubic'),
    acTada: kf([
      [0.00, { s: 1, r: 0 }], [0.10, { s: 0.9, r: -3 }], [0.20, { s: 0.9, r: -3 }],
      [0.30, { s: 1.1, r: 3 }], [0.40, { s: 1.1, r: -3 }], [0.50, { s: 1.1, r: 3 }],
      [0.60, { s: 1.1, r: -3 }], [0.70, { s: 1.1, r: 3 }], [0.80, { s: 1.1, r: -3 }],
      [0.90, { s: 1.1, r: 3 }], [1.00, { s: 1, r: 0 }]
    ], 'inOutCubic'),
    acWobble: kf([
      [0.00, { x: 0, r: 0 }], [0.15, { x: -25, r: -5 }], [0.30, { x: 20, r: 3 }],
      [0.45, { x: -15, r: -3 }], [0.60, { x: 10, r: 2 }], [0.75, { x: -5, r: -1 }],
      [1.00, { x: 0, r: 0 }]
    ], 'inOutCubic'),
    acJello: kf([
      [0.000, { kx: 0, ky: 0 }], [0.111, { kx: 0, ky: 0 }],
      [0.222, { kx: -12.5, ky: -12.5 }], [0.333, { kx: 6.25, ky: 6.25 }],
      [0.444, { kx: -3.125, ky: -3.125 }], [0.555, { kx: 1.5625, ky: 1.5625 }],
      [0.666, { kx: -0.78125, ky: -0.78125 }], [0.777, { kx: 0.39, ky: 0.39 }],
      [0.888, { kx: -0.195, ky: -0.195 }], [1.000, { kx: 0, ky: 0 }]
    ], 'inOutCubic'),
    acHeartBeat: kf([
      [0.00, { s: 1 }], [0.14, { s: 1.3 }], [0.28, { s: 1 }],
      [0.42, { s: 1.3 }], [0.70, { s: 1 }], [1.00, { s: 1 }]
    ], 'inOutQuad'),
  };

  const ANIMATE_OUT = {
    acFadeOut:        kf([[0, { a: 1 }], [1, { a: 0 }]], 'inQuad'),
    acFadeOutDown:    scaled(kf([[0, { y: 0, a: 1 }], [1, { y: 100, a: 0 }]], 'inCubic'), 100),
    acFadeOutLeft:    scaled(kf([[0, { x: 0, a: 1 }], [1, { x: -100, a: 0 }]], 'inCubic'), 100),
    acFadeOutRight:   scaled(kf([[0, { x: 0, a: 1 }], [1, { x: 100, a: 0 }]], 'inCubic'), 100),
    acFadeOutUp:      scaled(kf([[0, { y: 0, a: 1 }], [1, { y: -100, a: 0 }]], 'inCubic'), 100),
    acZoomOut: kf([
      [0.00, { s: 1, a: 1 }], [0.50, { s: 0.3, a: 0 }], [1.00, { s: 0.3, a: 0 }]
    ], 'inCubic'),
    acRotateOut:      kf([[0, { r: 0, a: 1 }], [1, { r: 200, a: 0 }]], 'inCubic'),
    acRollOut:        scaled(kf([[0, { x: 0, r: 0, a: 1 }], [1, { x: 100, r: 120, a: 0 }]], 'inCubic'), 100),
    acHinge: kf([
      [0.00, { r: 0, y: 0, a: 1 }], [0.20, { r: 80, a: 1 }], [0.40, { r: 60, a: 1 }],
      [0.60, { r: 80, a: 1 }], [0.80, { r: 60, a: 1 }], [1.00, { r: 60, y: 700, a: 0 }]
    ], 'inOutQuad'),
    acBounceOut: kf([
      [0.00, { s: 1, a: 1 }], [0.20, { s: 0.9, a: 1 }],
      [0.50, { s: 1.1, a: 1 }], [0.55, { s: 1.1, a: 1 }],
      [1.00, { s: 0.3, a: 0 }]
    ], 'inCubic'),
  };

  // ===========================================================================
  // B. MAGIC ANIMATIONS — MIT, Copyright (c) 2022 Christian Pucci
  //    https://github.com/miniMAC/magic — ported from dist/magic.css @keyframes.
  // ===========================================================================
  const MAGIC = {
    mgPuffIn:      kf([[0, { s: 2, a: 0 }], [1, { s: 1, a: 1 }]], 'outQuart'),
    mgVanishIn:    kf([[0, { s: 2, a: 0 }], [1, { s: 1, a: 1 }]], 'outExpo'),
    mgOpenDownLeft:    kf([[0, { r: -90, a: 0 }], [1, { r: 0, a: 1 }]], 'outQuart'),
    mgOpenDownRight:   kf([[0, { r: 90, a: 0 }], [1, { r: 0, a: 1 }]], 'outQuart'),
    mgOpenUpLeft:      kf([[0, { r: 90, a: 0 }], [1, { r: 0, a: 1 }]], 'outQuart'),
    mgOpenUpRight:     kf([[0, { r: -90, a: 0 }], [1, { r: 0, a: 1 }]], 'outQuart'),
    mgPerspectiveDown: kf([[0, { sy: 0.1, y: -60, a: 0 }], [1, { sy: 1, y: 0, a: 1 }]], 'outQuart'),
    mgPerspectiveUp:   kf([[0, { sy: 0.1, y: 60, a: 0 }], [1, { sy: 1, y: 0, a: 1 }]], 'outQuart'),
    mgPerspectiveLeft: kf([[0, { sx: 0.1, x: -60, a: 0 }], [1, { sx: 1, x: 0, a: 1 }]], 'outQuart'),
    mgPerspectiveRight:kf([[0, { sx: 0.1, x: 60, a: 0 }], [1, { sx: 1, x: 0, a: 1 }]], 'outQuart'),
    mgRotateDown:      kf([[0, { r: -90, a: 0 }], [1, { r: 0, a: 1 }]], 'outBack'),
    mgRotateUp:        kf([[0, { r: 90, a: 0 }], [1, { r: 0, a: 1 }]], 'outBack'),
    mgRotateLeft:      kf([[0, { r: -45, x: -80, a: 0 }], [1, { r: 0, x: 0, a: 1 }]], 'outBack'),
    mgRotateRight:     kf([[0, { r: 45, x: 80, a: 0 }], [1, { r: 0, x: 0, a: 1 }]], 'outBack'),
    mgSlideDown:       scaled(kf([[0, { y: -600, a: 1 }], [1, { y: 0, a: 1 }]], 'outExpo'), 600),
    mgSlideUp:         scaled(kf([[0, { y: 600, a: 1 }], [1, { y: 0, a: 1 }]], 'outExpo'), 600),
    mgSlideLeft:       scaled(kf([[0, { x: -600, a: 1 }], [1, { x: 0, a: 1 }]], 'outExpo'), 600),
    mgSlideRight:      scaled(kf([[0, { x: 600, a: 1 }], [1, { x: 0, a: 1 }]], 'outExpo'), 600),
    mgFoolishIn: kf([
      [0.00, { s: 0.5, r: 0, a: 0 }],
      [0.20, { s: 1.2, r: -20, a: 0.4 }],
      [0.40, { s: 0.9, r: 15, a: 0.7 }],
      [0.60, { s: 1.05, r: -10, a: 1 }],
      [0.80, { s: 0.98, r: 5, a: 1 }],
      [1.00, { s: 1, r: 0, a: 1 }]
    ], 'outCubic'),
    mgTwisterInDown: kf([
      [0.00, { s: 0.0, r: 360, y: -200, a: 0 }],
      [0.30, { s: 0.6, r: 180, y: -60, a: 1 }],
      [1.00, { s: 1, r: 0, y: 0, a: 1 }]
    ], 'outCubic'),
    mgTwisterInUp: kf([
      [0.00, { s: 0.0, r: -360, y: 200, a: 0 }],
      [0.30, { s: 0.6, r: -180, y: 60, a: 1 }],
      [1.00, { s: 1, r: 0, y: 0, a: 1 }]
    ], 'outCubic'),
    mgSwap: kf([
      [0.00, { s: 0, x: -200, y: -100, a: 0 }],
      [0.50, { s: 0.6, x: 60, y: 30, a: 1 }],
      [1.00, { s: 1, x: 0, y: 0, a: 1 }]
    ], 'outCubic'),
    mgSwashIn:  kf([[0, { s: 0, a: 0 }], [0.8, { s: 0.9, a: 1 }], [1, { s: 1, a: 1 }]], 'outBack'),
    mgTinIn: kf([
      [0.00, { sx: 0, sy: 0, x: -900, a: 0 }],
      [0.50, { sx: 1, sy: 1, x: 0, a: 1 }],
      [0.70, { sx: 1, sy: 1, x: 10, a: 1 }],
      [0.85, { sx: 1, sy: 1, x: -5, a: 1 }],
      [1.00, { sx: 1, sy: 1, x: 0, a: 1 }]
    ], 'outCubic'),
    mgBoingInUp: kf([
      [0.00, { sy: 0.0, ky: 0, y: 100, a: 0 }],
      [0.40, { sy: 1.1, ky: -8, y: -10, a: 1 }],
      [0.70, { sy: 0.95, ky: 4, y: 4, a: 1 }],
      [1.00, { sy: 1, ky: 0, y: 0, a: 1 }]
    ], 'outCubic'),
    mgSpaceInDown:  kf([[0, { s: 2.5, y: -200, a: 0 }], [1, { s: 1, y: 0, a: 1 }]], 'outQuint'),
    mgSpaceInUp:    kf([[0, { s: 2.5, y: 200, a: 0 }], [1, { s: 1, y: 0, a: 1 }]], 'outQuint'),
    mgSpaceInLeft:  scaled(kf([[0, { s: 2.5, x: -200, a: 0 }], [1, { s: 1, x: 0, a: 1 }]], 'outQuint'), 200),
    mgSpaceInRight: scaled(kf([[0, { s: 2.5, x: 200, a: 0 }], [1, { s: 1, x: 0, a: 1 }]], 'outQuint'), 200),
  };

  // ===========================================================================
  // C. VIVIFY — MIT, Copyright (c) 2017 Martin Knize
  //    https://github.com/Martz90/vivify — ported from vivify.css @keyframes.
  // ===========================================================================
  const VIVIFY = {
    vvPopIn:        kf([[0, { s: 0.5, a: 0 }], [0.7, { s: 1.08, a: 1 }], [1, { s: 1, a: 1 }]], 'outCubic'),
    vvPopInTop:     kf([[0, { s: 0.5, y: -120, a: 0 }], [0.7, { s: 1.06, y: 6, a: 1 }], [1, { s: 1, y: 0, a: 1 }]], 'outCubic'),
    vvPopInBottom:  kf([[0, { s: 0.5, y: 120, a: 0 }], [0.7, { s: 1.06, y: -6, a: 1 }], [1, { s: 1, y: 0, a: 1 }]], 'outCubic'),
    vvPopInLeft:    kf([[0, { s: 0.5, x: -120, a: 0 }], [0.7, { s: 1.06, x: 6, a: 1 }], [1, { s: 1, x: 0, a: 1 }]], 'outCubic'),
    vvPopInRight:   kf([[0, { s: 0.5, x: 120, a: 0 }], [0.7, { s: 1.06, x: -6, a: 1 }], [1, { s: 1, x: 0, a: 1 }]], 'outCubic'),
    vvFadeInTop:    scaled(kf([[0, { y: -60, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 60),
    vvFadeInBottom: scaled(kf([[0, { y: 60, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 60),
    vvFadeInLeft:   scaled(kf([[0, { x: -60, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 60),
    vvFadeInRight:  scaled(kf([[0, { x: 60, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 60),
    vvDropInTop:    scaled(kf([
      [0.00, { y: -400, s: 1.1, a: 0 }],
      [0.70, { y: 14, s: 0.98, a: 1 }],
      [0.85, { y: -6, s: 1.01, a: 1 }],
      [1.00, { y: 0, s: 1, a: 1 }]
    ], 'outCubic'), 400),
    vvDropInBottom: scaled(kf([
      [0.00, { y: 400, s: 1.1, a: 0 }],
      [0.70, { y: -14, s: 0.98, a: 1 }],
      [0.85, { y: 6, s: 1.01, a: 1 }],
      [1.00, { y: 0, s: 1, a: 1 }]
    ], 'outCubic'), 400),
    vvFlipInX:      kf([[0, { sy: -1, a: 0 }], [0.5, { sy: 0.1, a: 0.5 }], [1, { sy: 1, a: 1 }]], 'outCubic'),
    vvFlipInY:      kf([[0, { sx: -1, a: 0 }], [0.5, { sx: 0.1, a: 0.5 }], [1, { sx: 1, a: 1 }]], 'outCubic'),
    vvRollInLeft:   scaled(kf([[0, { x: -300, r: -180, a: 0 }], [1, { x: 0, r: 0, a: 1 }]], 'outQuart'), 300),
    vvRollInRight:  scaled(kf([[0, { x: 300, r: 180, a: 0 }], [1, { x: 0, r: 0, a: 1 }]], 'outQuart'), 300),
    vvSwoopInLeft:  scaled(kf([
      [0.00, { x: -500, y: -120, r: -25, s: 0.7, a: 0 }],
      [0.60, { x: 20, y: 10, r: 4, s: 1.02, a: 1 }],
      [1.00, { x: 0, y: 0, r: 0, s: 1, a: 1 }]
    ], 'outCubic'), 500),
    vvSwoopInRight: scaled(kf([
      [0.00, { x: 500, y: -120, r: 25, s: 0.7, a: 0 }],
      [0.60, { x: -20, y: 10, r: -4, s: 1.02, a: 1 }],
      [1.00, { x: 0, y: 0, r: 0, s: 1, a: 1 }]
    ], 'outCubic'), 500),
    vvShrinkIn:     kf([[0, { s: 1.6, a: 0 }], [1, { s: 1, a: 1 }]], 'outQuart'),
    vvGrowIn:       kf([[0, { s: 0.4, a: 0 }], [1, { s: 1, a: 1 }]], 'outQuart'),
    vvSpinIn:       kf([[0, { s: 0.2, r: -270, a: 0 }], [1, { s: 1, r: 0, a: 1 }]], 'outQuart'),
    vvSlideInTop:   scaled(kf([[0, { y: -900, a: 1 }], [1, { y: 0, a: 1 }]], 'outQuint'), 900),
    vvSlideInBottom:scaled(kf([[0, { y: 900, a: 1 }], [1, { y: 0, a: 1 }]], 'outQuint'), 900),
    vvSlideInLeft:  scaled(kf([[0, { x: -900, a: 1 }], [1, { x: 0, a: 1 }]], 'outQuint'), 900),
    vvSlideInRight: scaled(kf([[0, { x: 900, a: 1 }], [1, { x: 0, a: 1 }]], 'outQuint'), 900),
    vvPulsate:      kf([[0, { s: 1 }], [0.5, { s: 1.08 }], [1, { s: 1 }]], 'inOutSine'),
    vvFlash:        kf([[0, { a: 1 }], [0.5, { a: 0.2 }], [1, { a: 1 }]], 'inOutSine'),
    vvShakeX:       kf([
      [0, { x: 0 }], [0.2, { x: -12 }], [0.4, { x: 12 }],
      [0.6, { x: -8 }], [0.8, { x: 8 }], [1, { x: 0 }]
    ], 'linear'),
    vvShakeY:       kf([
      [0, { y: 0 }], [0.2, { y: -12 }], [0.4, { y: 12 }],
      [0.6, { y: -8 }], [0.8, { y: 8 }], [1, { y: 0 }]
    ], 'linear'),
  };

  // ===========================================================================
  // D. TUESDAY — MIT, Copyright (c) 2015-2020 Shakr Media Co., Ltd.
  //    https://github.com/shakrmedia/tuesday — ported from build/tuesday.css.
  //    Tuesday's quirky, short, broadcast-style moves suit cut-paper collage well.
  // ===========================================================================
  const TUESDAY = {
    tdFadeIn:       kf([[0, { a: 0 }], [1, { a: 1 }]], 'linear'),
    tdFadeInDown:   scaled(kf([[0, { y: -10, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 10),
    tdFadeInUp:     scaled(kf([[0, { y: 10, a: 0 }], [1, { y: 0, a: 1 }]], 'outQuart'), 10),
    tdFadeInLeft:   scaled(kf([[0, { x: 10, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 10),
    tdFadeInRight:  scaled(kf([[0, { x: -10, a: 0 }], [1, { x: 0, a: 1 }]], 'outQuart'), 10),
    tdExpandIn:     kf([[0, { s: 0.85, a: 0 }], [1, { s: 1, a: 1 }]], 'outQuart'),
    tdExpandInBounce: kf([
      [0.00, { s: 0.85, a: 0 }], [0.70, { s: 1.03, a: 1 }], [1.00, { s: 1, a: 1 }]
    ], 'outQuart'),
    tdShrinkIn:     kf([[0, { s: 1.2, a: 0 }], [1, { s: 1, a: 1 }]], 'outQuart'),
    tdShrinkInBounce: kf([
      [0.00, { s: 1.2, a: 0 }], [0.70, { s: 0.95, a: 1 }], [1.00, { s: 1, a: 1 }]
    ], 'outQuart'),
    tdStampIn: kf([
      [0.00, { s: 1.3, a: 0 }], [0.50, { s: 1.12, a: 1 }],
      [0.70, { s: 1, a: 1 }], [0.90, { s: 1.03, a: 1 }], [1.00, { s: 1, a: 1 }]
    ], 'inQuart'),
    tdStampInSwing: kf([
      [0.00, { s: 1.3, r: -10, a: 0 }], [0.50, { s: 1.12, r: -5, a: 1 }],
      [0.70, { s: 1, r: -2, a: 1 }], [0.90, { s: 1.03, r: 1, a: 1 }], [1.00, { s: 1, r: 0, a: 1 }]
    ], 'inQuart'),
    tdSwingIn: kf([
      [0.00, { r: -10, s: 0.85, a: 0 }], [0.70, { r: 1, s: 1, a: 1 }], [1.00, { r: 0, s: 1, a: 1 }]
    ], 'outQuart'),
    tdHingeFlipIn: kf([
      [0.00, { sy: 1, r: 0, a: 0 }], [0.50, { sy: 0.985, r: -3, a: 0.7 }], [1.00, { sy: 1, r: 0, a: 1 }]
    ], 'inOutCubic'),
    tdDropInLeft: kf([
      [0.00, { y: 0, r: 0, a: 0 }], [0.01, { y: -15, r: 2, a: 1 }],
      [0.50, { y: 0, r: 0, a: 1 }], [0.75, { y: 0, r: -0.5, a: 1 }], [1.00, { y: 0, r: 0, a: 1 }]
    ], 'outQuart'),
    tdDropInRight: kf([
      [0.00, { y: 0, r: 0, a: 0 }], [0.01, { y: -15, r: -2, a: 1 }],
      [0.50, { y: 0, r: 0, a: 1 }], [0.75, { y: 0, r: 0.5, a: 1 }], [1.00, { y: 0, r: 0, a: 1 }]
    ], 'outQuart'),
    tdPlopIn: kf([
      [0.00, { sx: 0.9, sy: 0.9, a: 0 }], [0.10, { sx: 0.7, sy: 1.3, a: 1 }],
      [0.70, { sx: 1.1, sy: 0.95, a: 1 }], [0.90, { sx: 0.97, sy: 1.05, a: 1 }],
      [1.00, { sx: 1, sy: 1, a: 1 }]
    ], 'outCubic'),
    tdPlopInDown: kf([
      [0.00, { sx: 0.9, sy: 0.8, y: -10, a: 0 }], [0.10, { sx: 0.8, sy: 1.3, y: -4, a: 1 }],
      [0.70, { sx: 1, sy: 0.95, y: 0, a: 1 }], [1.00, { sx: 1, sy: 1, y: 0, a: 1 }]
    ], 'outCubic'),
    tdPlopInUp: kf([
      [0.00, { sx: 0.9, sy: 0.8, y: 10, a: 0 }], [0.10, { sx: 0.8, sy: 1.3, y: 4, a: 1 }],
      [0.70, { sx: 1, sy: 0.95, y: 0, a: 1 }], [1.00, { sx: 1, sy: 1, y: 0, a: 1 }]
    ], 'outCubic'),
  };

  // ===========================================================================
  // E. WOAH.CSS — MIT, Copyright (c) 2018 Joe Rezendes
  //    https://github.com/joerez/Woah.css — the eccentric ones, tamed to one cycle.
  // ===========================================================================
  const WOAH = {
    whSpiralIn: kf([
      [0.00, { r: -720, x: -150, y: -300, s: 0.1, a: 0 }],
      [0.35, { r: -300, x: -60, y: -120, s: 0.6, a: 1 }],
      [0.70, { r: -80, x: -10, y: -20, s: 0.95, a: 1 }],
      [1.00, { r: 0, x: 0, y: 0, s: 1, a: 1 }]
    ], 'outCubic'),
    whSpiralOut: kf([
      [0.00, { r: 0, x: 0, y: 0, s: 1, a: 1 }],
      [1.00, { r: 720, x: 150, y: 300, s: 0.1, a: 0 }]
    ], 'inCubic'),
    whPendulum: kf([
      [0.00, { r: 0 }], [0.25, { r: 22 }], [0.50, { r: 0 }],
      [0.75, { r: -22 }], [1.00, { r: 0 }]
    ], 'inOutSine'),
    whRubberBounce: kf([
      [0.00, { sx: 1, sy: 1, y: 0 }], [0.20, { sx: 1.2, sy: 0.8, y: 0 }],
      [0.45, { sx: 0.9, sy: 1.15, y: -40 }], [0.70, { sx: 1.05, sy: 0.95, y: 0 }],
      [0.85, { sx: 0.98, sy: 1.02, y: -8 }], [1.00, { sx: 1, sy: 1, y: 0 }]
    ], 'inOutQuad'),
    whSlinky: kf([
      [0.00, { sy: 0.2, y: -120, a: 0 }], [0.35, { sy: 1.25, y: 10, a: 1 }],
      [0.60, { sy: 0.9, y: -6, a: 1 }], [0.80, { sy: 1.05, y: 2, a: 1 }],
      [1.00, { sy: 1, y: 0, a: 1 }]
    ], 'outCubic'),
    whJelly: kf([
      [0.00, { sx: 1, sy: 1 }], [0.25, { sx: 1.25, sy: 0.75 }],
      [0.50, { sx: 0.75, sy: 1.25 }], [0.75, { sx: 1.1, sy: 0.9 }],
      [1.00, { sx: 1, sy: 1 }]
    ], 'inOutCubic'),
    whVortex: kf([
      [0.00, { r: 540, s: 0.0, a: 0 }], [0.50, { r: 180, s: 0.7, a: 1 }],
      [1.00, { r: 0, s: 1, a: 1 }]
    ], 'outQuint'),
    whTumbleDown: kf([
      [0.00, { y: -400, r: -200, s: 0.6, a: 0 }],
      [0.55, { y: 20, r: 25, s: 1.03, a: 1 }],
      [0.80, { y: -8, r: -8, s: 0.99, a: 1 }],
      [1.00, { y: 0, r: 0, s: 1, a: 1 }]
    ], 'outCubic'),
  };

  // ---------------------------------------------------------------------------
  // REGISTER everything into the existing MOTION banks.
  // ---------------------------------------------------------------------------
  const ENTRANCES = Object.assign({}, ANIMATE_IN, MAGIC, VIVIFY, TUESDAY, {
    whSpiralIn: WOAH.whSpiralIn, whSlinky: WOAH.whSlinky,
    whVortex: WOAH.whVortex, whTumbleDown: WOAH.whTumbleDown
  });
  const EMPHASIS = Object.assign({}, ANIMATE_EMPHASIS, {
    vvPulsate: VIVIFY.vvPulsate, vvFlash: VIVIFY.vvFlash,
    vvShakeX: VIVIFY.vvShakeX, vvShakeY: VIVIFY.vvShakeY,
    whPendulum: WOAH.whPendulum, whRubberBounce: WOAH.whRubberBounce, whJelly: WOAH.whJelly
  });
  const EXITS = Object.assign({}, ANIMATE_OUT, { whSpiralOut: WOAH.whSpiralOut });

  M.entries = M.entries || {};
  M.emphasis = M.emphasis || {};
  M.exits = M.exits || {};
  Object.assign(M.entries, ENTRANCES);
  Object.assign(M.emphasis, EMPHASIS);
  Object.assign(M.exits, EXITS);

  // Provenance, so the quality gate and the credits tool can report where a move came from.
  M.portSources = {
    ac: { name: 'Animate.css 3.7.2', licence: 'MIT', holder: 'Daniel Eden',
          url: 'https://github.com/animate-css/animate.css/tree/3.7.2' },
    mg: { name: 'Magic Animations', licence: 'MIT', holder: 'Christian Pucci',
          url: 'https://github.com/miniMAC/magic' },
    vv: { name: 'Vivify', licence: 'MIT', holder: 'Martin Knize',
          url: 'https://github.com/Martz90/vivify' },
    td: { name: 'Tuesday', licence: 'MIT', holder: 'Shakr Media Co., Ltd.',
          url: 'https://github.com/shakrmedia/tuesday' },
    wh: { name: 'Woah.css', licence: 'MIT', holder: 'Joe Rezendes',
          url: 'https://github.com/joerez/Woah.css' },
  };
  M.portOf = function (name) {
    const p = M.portSources[String(name).slice(0, 2)];
    return p || null;
  };

  M.portCounts = {
    entrances: Object.keys(ENTRANCES).length,
    emphasis: Object.keys(EMPHASIS).length,
    exits: Object.keys(EXITS).length,
    total: Object.keys(ENTRANCES).length + Object.keys(EMPHASIS).length + Object.keys(EXITS).length
  };

  if (typeof console !== 'undefined' && console.debug) {
    console.debug('motion_ports: +' + M.portCounts.total + ' ported moves ('
      + M.portCounts.entrances + ' in, ' + M.portCounts.emphasis + ' emphasis, '
      + M.portCounts.exits + ' out)');
  }
})();
