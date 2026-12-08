// motion.js — the vbum motion library.
//
// A deterministic, Canvas-native motion system for the Editorial Essay Collage style.
// Every move is a PURE FUNCTION of normalised progress u (0..1) and returns a transform:
//   { dx, dy, da, ds, sx, sy, alpha, skx, sky }
// dx,dy  pixel offset from the resting position
// da     extra rotation in radians
// ds     uniform scale multiplier (1 = resting size)
// sx,sy  optional non-uniform scale (default = ds)
// alpha  opacity multiplier
// skx,sky horizontal / vertical skew in radians (used for flips and jello)
//
// Nothing here touches the DOM, CSS or the clock, so the same t always gives the
// same frame and frame-by-frame video export stays byte-stable.
//
// Motion vocabulary (names and feel) is an original Canvas implementation inspired by the
// conventions of open-source CSS/JS motion libraries released under the MIT licence:
//   Magic Animations CSS  — MIT, Copyright (c) 2022 Christian Pucci
//   AnimXYZ               — MIT, Copyright (c) 2019-present Ingram Projects
//   Animate Plus          — MIT, Copyright (c) 2017-2018 Benjamin De Cock
//   Motion (motion.dev)   — MIT, Copyright (c) 2024 Motion B.V.
// No code was copied from any of them; see THIRD_PARTY_NOTICES.md.
(function () {
  'use strict';

  const M = (window.MOTION = {});
  const TAU = Math.PI * 2;
  const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  M.clamp = clamp;
  M.lerp = lerp;

  // ---------------------------------------------------------------------------
  // 1. EASING — 30 curves. Every one is f(0)=0, f(1)=1.
  // ---------------------------------------------------------------------------
  const pow = Math.pow, sin = Math.sin, cos = Math.cos, PI = Math.PI;
  const c1 = 1.70158, c2 = c1 * 1.525, c3 = c1 + 1, c4 = TAU / 3, c5 = TAU / 4.5;

  function bounceOut(u) {
    const n = 7.5625, d = 2.75;
    if (u < 1 / d) return n * u * u;
    if (u < 2 / d) return n * (u -= 1.5 / d) * u + 0.75;
    if (u < 2.5 / d) return n * (u -= 2.25 / d) * u + 0.9375;
    return n * (u -= 2.625 / d) * u + 0.984375;
  }

  const E = (M.ease = {
    linear:      (u) => u,
    inQuad:      (u) => u * u,
    outQuad:     (u) => 1 - (1 - u) * (1 - u),
    inOutQuad:   (u) => (u < 0.5 ? 2 * u * u : 1 - pow(-2 * u + 2, 2) / 2),
    inCubic:     (u) => u * u * u,
    outCubic:    (u) => 1 - pow(1 - u, 3),
    inOutCubic:  (u) => (u < 0.5 ? 4 * u * u * u : 1 - pow(-2 * u + 2, 3) / 2),
    inQuart:     (u) => u * u * u * u,
    outQuart:    (u) => 1 - pow(1 - u, 4),
    inOutQuart:  (u) => (u < 0.5 ? 8 * u * u * u * u : 1 - pow(-2 * u + 2, 4) / 2),
    inQuint:     (u) => pow(u, 5),
    outQuint:    (u) => 1 - pow(1 - u, 5),
    inOutQuint:  (u) => (u < 0.5 ? 16 * pow(u, 5) : 1 - pow(-2 * u + 2, 5) / 2),
    inSine:      (u) => 1 - cos((u * PI) / 2),
    outSine:     (u) => sin((u * PI) / 2),
    inOutSine:   (u) => -(cos(PI * u) - 1) / 2,
    inExpo:      (u) => (u === 0 ? 0 : pow(2, 10 * u - 10)),
    outExpo:     (u) => (u === 1 ? 1 : 1 - pow(2, -10 * u)),
    inOutExpo:   (u) => (u === 0 ? 0 : u === 1 ? 1 : u < 0.5 ? pow(2, 20 * u - 10) / 2 : (2 - pow(2, -20 * u + 10)) / 2),
    inCirc:      (u) => 1 - Math.sqrt(1 - pow(u, 2)),
    outCirc:     (u) => Math.sqrt(1 - pow(u - 1, 2)),
    inOutCirc:   (u) => (u < 0.5 ? (1 - Math.sqrt(1 - pow(2 * u, 2))) / 2 : (Math.sqrt(1 - pow(-2 * u + 2, 2)) + 1) / 2),
    inBack:      (u) => c3 * u * u * u - c1 * u * u,
    outBack:     (u) => 1 + c3 * pow(u - 1, 3) + c1 * pow(u - 1, 2),
    inOutBack:   (u) => (u < 0.5
      ? (pow(2 * u, 2) * ((c2 + 1) * 2 * u - c2)) / 2
      : (pow(2 * u - 2, 2) * ((c2 + 1) * (u * 2 - 2) + c2) + 2) / 2),
    inElastic:   (u) => (u === 0 ? 0 : u === 1 ? 1 : -pow(2, 10 * u - 10) * sin((u * 10 - 10.75) * c4)),
    outElastic:  (u) => (u === 0 ? 0 : u === 1 ? 1 : pow(2, -10 * u) * sin((u * 10 - 0.75) * c4) + 1),
    inOutElastic:(u) => (u === 0 ? 0 : u === 1 ? 1 : u < 0.5
      ? -(pow(2, 20 * u - 10) * sin((20 * u - 11.125) * c5)) / 2
      : (pow(2, -20 * u + 10) * sin((20 * u - 11.125) * c5)) / 2 + 1),
    inBounce:    (u) => 1 - bounceOut(1 - u),
    outBounce:   bounceOut,
    inOutBounce: (u) => (u < 0.5 ? (1 - bounceOut(1 - 2 * u)) / 2 : (1 + bounceOut(2 * u - 1)) / 2),
    // paper-true: a short settle like card stock landing on a desk
    paperSettle: (u) => 1 - pow(1 - u, 3) * cos(u * PI * 1.6) * (1 - u * 0.35),
  });

  // Stepped easing for the 12 fps hand-animated cutout feel.
  M.step = (u, fps, dur) => {
    const steps = Math.max(1, Math.round((dur || 0.34) * (fps || 12)));
    return clamp(Math.round(u * steps) / steps);
  };

  // ---------------------------------------------------------------------------
  // 2. THE TRANSFORM — identity and helpers
  // ---------------------------------------------------------------------------
  const ID = () => ({ dx: 0, dy: 0, da: 0, ds: 1, sx: null, sy: null, alpha: 1, skx: 0, sky: 0 });
  M.identity = ID;

  // Combine two transforms (b applied on top of a).
  M.compose = function (a, b) {
    return {
      dx: a.dx + b.dx, dy: a.dy + b.dy, da: a.da + b.da,
      ds: a.ds * b.ds,
      sx: (a.sx == null ? a.ds : a.sx) * (b.sx == null ? b.ds : b.sx),
      sy: (a.sy == null ? a.ds : a.sy) * (b.sy == null ? b.ds : b.sy),
      alpha: a.alpha * b.alpha,
      skx: a.skx + b.skx, sky: a.sky + b.sky
    };
  };

  // Apply a transform to a 2D context already translated to the element's resting point.
  M.apply = function (c, tf) {
    c.translate(tf.dx, tf.dy);
    if (tf.da) c.rotate(tf.da);
    const sx = tf.sx == null ? tf.ds : tf.sx;
    const sy = tf.sy == null ? tf.ds : tf.sy;
    if (tf.skx || tf.sky) c.transform(1, tf.sky, tf.skx, 1, 0, 0);
    if (sx !== 1 || sy !== 1) c.scale(sx, sy);
    if (tf.alpha !== 1) c.globalAlpha *= clamp(tf.alpha);
  };

  // ---------------------------------------------------------------------------
  // 3. ENTRY MOVES — 48 named entrances.
  //    Each: fn(u, o) where u is eased progress 0..1 and o is per-call options
  //    ({ dist, spin, seed, dir }). Returns a transform.
  // ---------------------------------------------------------------------------
  const D = (o, d) => (o && o.dist != null ? o.dist : d);
  const SP = (o, d) => (o && o.spin != null ? o.spin : d);
  const SIDE = (o) => (o && o.dir ? o.dir : 1);

  const ENTRY = {
    // --- slides (8) -----------------------------------------------------------
    slideLeft:      (u, o) => ({ ...ID(), dx: lerp(-D(o, 340), 0, u), alpha: clamp(u * 2.2) }),
    slideRight:     (u, o) => ({ ...ID(), dx: lerp(D(o, 340), 0, u), alpha: clamp(u * 2.2) }),
    slideUp:        (u, o) => ({ ...ID(), dy: lerp(D(o, 300), 0, u), alpha: clamp(u * 2.2) }),
    slideDown:      (u, o) => ({ ...ID(), dy: lerp(-D(o, 300), 0, u), alpha: clamp(u * 2.2) }),
    slideDiagTL:    (u, o) => ({ ...ID(), dx: lerp(-D(o, 280), 0, u), dy: lerp(-D(o, 200), 0, u), alpha: clamp(u * 2) }),
    slideDiagTR:    (u, o) => ({ ...ID(), dx: lerp(D(o, 280), 0, u), dy: lerp(-D(o, 200), 0, u), alpha: clamp(u * 2) }),
    slideDiagBL:    (u, o) => ({ ...ID(), dx: lerp(-D(o, 280), 0, u), dy: lerp(D(o, 200), 0, u), alpha: clamp(u * 2) }),
    slideDiagBR:    (u, o) => ({ ...ID(), dx: lerp(D(o, 280), 0, u), dy: lerp(D(o, 200), 0, u), alpha: clamp(u * 2) }),

    // --- drops and gravity (6) ------------------------------------------------
    drop:           (u, o) => ({ ...ID(), dy: lerp(-D(o, 260), 0, bounceOut(u)), da: lerp(SP(o, 0.08), 0, u), alpha: clamp(u * 3) }),
    dropHeavy:      (u, o) => ({ ...ID(), dy: lerp(-D(o, 420), 0, E.outQuint(u)), ds: lerp(1.08, 1, E.outBack(u)), alpha: clamp(u * 4) }),
    dropTilt:       (u, o) => ({ ...ID(), dy: lerp(-D(o, 300), 0, E.outBounce(u)), da: lerp(SP(o, -0.22), 0, E.outBack(u)), alpha: clamp(u * 3) }),
    pinboard:       (u, o) => ({ ...ID(), dx: lerp(D(o, 70), 0, u), dy: lerp(-D(o, 210), 0, E.outBounce(u)), da: lerp(SP(o, -0.1), 0, E.outElastic(u)), alpha: clamp(u * 3) }),
    deckShuffle:    (u, o) => ({ ...ID(), dx: lerp(-D(o, 150), 0, E.outCubic(u)), dy: lerp(D(o, 110), 0, E.outCubic(u)), da: lerp(SP(o, 0.14), 0, E.outBack(u)), ds: lerp(0.8, 1, E.outCubic(u)), alpha: clamp(u * 2.4) }),
    tumbleIn:       (u, o) => ({ ...ID(), dx: lerp(-D(o, 260), 0, E.outCubic(u)), dy: lerp(-D(o, 160), 0, E.outBounce(u)), da: lerp(SP(o, -0.9), 0, E.outCubic(u)), alpha: clamp(u * 2.4) }),

    // --- zoom and scale (7) ---------------------------------------------------
    zoomIn:         (u) => ({ ...ID(), ds: lerp(0.3, 1, E.outCubic(u)), alpha: clamp(u * 2.2) }),
    zoomSnap:       (u) => ({ ...ID(), ds: lerp(0.55, 1, E.outBack(u)), alpha: clamp(u * 3) }),
    zoomOutIn:      (u) => ({ ...ID(), ds: lerp(1.45, 1, E.outQuint(u)), alpha: clamp(u * 2.4) }),
    popIn:          (u) => ({ ...ID(), ds: lerp(0.1, 1, E.outElastic(u)), alpha: clamp(u * 5) }),
    stampDown:      (u) => ({ ...ID(), ds: lerp(1.9, 1, E.outExpo(u)), da: lerp(0.05, 0, E.outExpo(u)), alpha: clamp(u * 6) }),
    scaleX:         (u) => ({ ...ID(), sx: lerp(0.02, 1, E.outCubic(u)), sy: 1, alpha: clamp(u * 3) }),
    scaleY:         (u) => ({ ...ID(), sx: 1, sy: lerp(0.02, 1, E.outCubic(u)), alpha: clamp(u * 3) }),

    // --- rotations and spins (6) ----------------------------------------------
    spinIn:         (u, o) => ({ ...ID(), da: lerp(SP(o, -TAU * 0.5), 0, E.outCubic(u)), ds: lerp(0.4, 1, E.outCubic(u)), alpha: clamp(u * 2.2) }),
    swingIn:        (u, o) => ({ ...ID(), da: lerp(SP(o, -0.55), 0, E.outElastic(u)), dy: lerp(-D(o, 90), 0, E.outCubic(u)), alpha: clamp(u * 3) }),
    pivotCorner:    (u, o) => ({ ...ID(), da: lerp(SP(o, 0.42), 0, E.outBack(u)), dx: lerp(-D(o, 120), 0, E.outBack(u)), alpha: clamp(u * 2.6) }),
    rollInLeft:     (u, o) => ({ ...ID(), dx: lerp(-D(o, 380), 0, E.outCubic(u)), da: lerp(SP(o, -TAU * 0.35), 0, E.outCubic(u)), alpha: clamp(u * 2.4) }),
    rollInRight:    (u, o) => ({ ...ID(), dx: lerp(D(o, 380), 0, E.outCubic(u)), da: lerp(SP(o, TAU * 0.35), 0, E.outCubic(u)), alpha: clamp(u * 2.4) }),
    cornerPeel:     (u, o) => ({ ...ID(), da: lerp(SP(o, 0.6), 0, E.outQuint(u)), skx: lerp(0.3, 0, E.outQuint(u)), ds: lerp(0.85, 1, E.outQuint(u)), alpha: clamp(u * 2.4) }),

    // --- flips (4) ------------------------------------------------------------
    flipX:          (u) => ({ ...ID(), sx: 1, sy: Math.abs(cos(lerp(PI / 2, 0, E.outCubic(u)))) * 0.3 + lerp(0, 1, E.outCubic(u)) * 0.7, alpha: clamp(u * 3) }),
    flipY:          (u) => ({ ...ID(), sy: 1, sx: Math.abs(cos(lerp(PI / 2, 0, E.outCubic(u)))) * 0.3 + lerp(0, 1, E.outCubic(u)) * 0.7, alpha: clamp(u * 3) }),
    cardFlip:       (u) => { const p = E.inOutCubic(u); return { ...ID(), sx: Math.abs(cos(lerp(PI, 0, p))), sy: 1, alpha: clamp(u * 4) }; },
    foldOpen:       (u) => ({ ...ID(), sy: lerp(0.04, 1, E.outQuart(u)), skx: lerp(0.18, 0, E.outQuart(u)), alpha: clamp(u * 3) }),

    // --- fades and reveals (6) ------------------------------------------------
    fadeIn:         (u) => ({ ...ID(), alpha: E.outQuad(u) }),
    fadeUp:         (u, o) => ({ ...ID(), dy: lerp(D(o, 56), 0, E.outCubic(u)), alpha: E.outQuad(u) }),
    fadeDown:       (u, o) => ({ ...ID(), dy: lerp(-D(o, 56), 0, E.outCubic(u)), alpha: E.outQuad(u) }),
    fadeScale:      (u) => ({ ...ID(), ds: lerp(0.92, 1, E.outCubic(u)), alpha: E.outQuad(u) }),
    ghostIn:        (u) => ({ ...ID(), ds: lerp(1.12, 1, E.outQuart(u)), alpha: pow(E.outQuad(u), 1.6) }),
    developPrint:   (u) => ({ ...ID(), ds: lerp(1.03, 1, E.outSine(u)), alpha: pow(clamp(u * 1.15), 2.2) }),

    // --- paper / medium-true (8) ---------------------------------------------
    pasteDown:      (u, o) => ({ ...ID(), dy: lerp(-D(o, 42), 0, E.outQuint(u)), ds: lerp(1.06, 1, E.outQuint(u)), da: lerp(SP(o, 0.05), 0, E.outQuint(u)), alpha: clamp(u * 4) }),
    tearOn:         (u, o) => ({ ...ID(), dx: lerp(-D(o, 60), 0, E.outQuart(u)), sx: lerp(0.3, 1, E.outQuart(u)), sy: lerp(0.96, 1, E.outQuart(u)), alpha: clamp(u * 3) }),
    tapeHinge:      (u, o) => ({ ...ID(), da: lerp(SP(o, -0.38), 0, E.outElastic(u)), dy: lerp(-D(o, 26), 0, E.outCubic(u)), alpha: clamp(u * 3.5) }),
    stackLand:      (u, o) => ({ ...ID(), dy: lerp(-D(o, 120), 0, E.paperSettle(u)), da: lerp(SP(o, 0.09), 0, E.paperSettle(u)), ds: lerp(1.04, 1, E.paperSettle(u)), alpha: clamp(u * 4) }),
    flutterIn:      (u, o) => {
      const p = E.outCubic(u);
      return { ...ID(), dy: lerp(-D(o, 230), 0, p), dx: sin(u * PI * 3) * 24 * (1 - p), da: sin(u * PI * 4) * 0.16 * (1 - p), alpha: clamp(u * 2.6) };
    },
    sheetSlideUp:   (u, o) => ({ ...ID(), dy: lerp(D(o, 420), 0, E.outQuint(u)), alpha: 1 }),
    clipPin:        (u, o) => ({ ...ID(), dy: lerp(-D(o, 160), 0, E.outBounce(u)), da: sin(u * PI * 2.4) * SP(o, 0.1) * (1 - u), alpha: clamp(u * 3.5) }),
    scanDown:       (u) => ({ ...ID(), sy: lerp(0.0, 1, E.outQuart(u)), dy: lerp(-40, 0, E.outQuart(u)), alpha: clamp(u * 3) }),

    // --- camera-driven (3) ----------------------------------------------------
    dollyIn:        (u, o) => ({ ...ID(), ds: lerp(1.22, 1, E.inOutCubic(u)), dx: lerp(D(o, 40), 0, E.inOutCubic(u)), alpha: clamp(u * 3) }),
    dollyOut:       (u, o) => ({ ...ID(), ds: lerp(0.78, 1, E.inOutCubic(u)), dy: lerp(-D(o, 30), 0, E.inOutCubic(u)), alpha: clamp(u * 3) }),
    whipIn:         (u, o) => ({ ...ID(), dx: lerp(D(o, 520) * SIDE(o), 0, E.outExpo(u)), skx: lerp(0.22 * SIDE(o), 0, E.outExpo(u)), alpha: clamp(u * 5) }),
  };
  M.entries = ENTRY;
  M.entryNames = Object.keys(ENTRY);

  // ---------------------------------------------------------------------------
  // 4. EMPHASIS MOVES — 12 loops that run while an element is on screen.
  //    fn(phase, o) where phase is 0..1 across ONE cycle.
  // ---------------------------------------------------------------------------
  const EMPH = {
    pulse:      (p, o) => ({ ...ID(), ds: 1 + sin(p * TAU) * (o && o.amt || 0.035) }),
    heartbeat:  (p, o) => { const k = o && o.amt || 0.08; const b = (x) => Math.max(0, sin(x * PI)); return { ...ID(), ds: 1 + (b(p * 2) * 0.6 + b(p * 2 - 0.35) * 0.4) * k }; },
    shakeX:     (p, o) => ({ ...ID(), dx: sin(p * TAU * 4) * (o && o.amt || 6) }),
    shakeY:     (p, o) => ({ ...ID(), dy: sin(p * TAU * 4) * (o && o.amt || 6) }),
    headShake:  (p, o) => ({ ...ID(), dx: sin(p * TAU * 3) * (o && o.amt || 9) * (1 - p), da: sin(p * TAU * 3) * 0.02 * (1 - p) }),
    wobble:     (p, o) => ({ ...ID(), dx: sin(p * TAU * 2) * (o && o.amt || 14), da: sin(p * TAU * 2 + 0.6) * 0.05 }),
    swing:      (p, o) => ({ ...ID(), da: sin(p * TAU) * (o && o.amt || 0.08) }),
    jello:      (p, o) => { const k = o && o.amt || 0.1, d = sin(p * TAU * 2) * k * (1 - p); return { ...ID(), skx: d, sky: -d * 0.6 }; },
    rubberBand: (p, o) => { const k = o && o.amt || 0.18, s = sin(p * PI); return { ...ID(), sx: 1 + k * s, sy: 1 - k * 0.7 * s }; },
    tada:       (p, o) => { const k = o && o.amt || 0.08; return { ...ID(), ds: 1 + sin(p * PI) * k, da: sin(p * TAU * 3) * 0.05 * sin(p * PI) }; },
    breathe:    (p, o) => ({ ...ID(), ds: 1 + sin(p * TAU) * (o && o.amt || 0.012) }),
    driftFloat: (p, o) => ({ ...ID(), dx: sin(p * TAU) * (o && o.amt || 5), dy: cos(p * TAU * 0.7) * (o && o.amt || 5) * 0.6, da: sin(p * TAU * 0.5) * 0.006 }),
  };
  M.emphasis = EMPH;
  M.emphasisNames = Object.keys(EMPH);

  // ---------------------------------------------------------------------------
  // 5. EXIT MOVES — 10 named exits. u goes 0 (on screen) -> 1 (gone).
  // ---------------------------------------------------------------------------
  const EXIT = {
    fadeOut:     (u) => ({ ...ID(), alpha: 1 - E.inQuad(u) }),
    slideOutL:   (u, o) => ({ ...ID(), dx: lerp(0, -D(o, 420), E.inCubic(u)), alpha: 1 - E.inQuad(u) }),
    slideOutR:   (u, o) => ({ ...ID(), dx: lerp(0, D(o, 420), E.inCubic(u)), alpha: 1 - E.inQuad(u) }),
    slideOutUp:  (u, o) => ({ ...ID(), dy: lerp(0, -D(o, 360), E.inCubic(u)), alpha: 1 - E.inQuad(u) }),
    slideOutDown:(u, o) => ({ ...ID(), dy: lerp(0, D(o, 360), E.inCubic(u)), alpha: 1 - E.inQuad(u) }),
    zoomOut:     (u) => ({ ...ID(), ds: lerp(1, 0.4, E.inCubic(u)), alpha: 1 - E.inQuad(u) }),
    shrinkAway:  (u) => ({ ...ID(), ds: lerp(1, 0.02, E.inBack(u)), alpha: 1 - u }),
    tumbleOut:   (u, o) => ({ ...ID(), dy: lerp(0, D(o, 400), E.inQuad(u)), da: lerp(0, SP(o, 0.8), E.inQuad(u)), alpha: 1 - E.inQuad(u) }),
    sheetSlideOff:(u, o) => ({ ...ID(), dy: lerp(0, -D(o, 460), E.inQuint(u)), alpha: 1 }),
    whipOut:     (u, o) => ({ ...ID(), dx: lerp(0, D(o, 560) * SIDE(o), E.inExpo(u)), skx: lerp(0, -0.22 * SIDE(o), E.inExpo(u)), alpha: 1 - E.inQuad(u) }),
  };
  M.exits = EXIT;
  M.exitNames = Object.keys(EXIT);

  // ---------------------------------------------------------------------------
  // 6. SCENE TRANSITIONS — 8 full-frame changes. Each paints over the whole canvas.
  //    fn(ctx, W, H, u, o) with u 0..1 across the transition.
  // ---------------------------------------------------------------------------
  const TRANS = {
    // Fast blurred camera whip (the reference style's own cut-hider).
    whip: function (c, W, H, u, o) {
      const dir = SIDE(o), k = sin(PI * clamp(u));
      if (k <= 0.002) return;
      c.save();
      for (let i = 1; i <= 6; i++) { c.globalAlpha = 0.10 * k; c.drawImage(c.canvas, dir * i * 30 * k, 0); }
      c.restore();
    },
    // A fresh paper sheet slid up over the old frame.
    sheetUp: function (c, W, H, u, o) {
      const y = lerp(H, 0, E.outQuint(clamp(u)));
      c.save();
      c.shadowColor = 'rgba(30,22,10,0.35)'; c.shadowBlur = 24; c.shadowOffsetY = -8;
      c.fillStyle = (o && o.color) || '#f0e9d9';
      c.fillRect(-20, y, W + 40, H + 40);
      c.restore();
    },
    // Horizontal paper wipe with a torn leading edge.
    tearWipe: function (c, W, H, u, o) {
      const x = lerp(-80, W + 80, E.inOutCubic(clamp(u)));
      const seed = (o && o.seed) || 9;
      c.save();
      c.fillStyle = (o && o.color) || '#f0e9d9';
      c.beginPath(); c.moveTo(-40, -40); c.lineTo(x, -40);
      for (let yy = -40; yy <= H + 40; yy += 9) {
        const n = sin(yy * 0.07 + seed) * 11 + sin(yy * 0.021 + seed * 2) * 17;
        c.lineTo(x + n, yy);
      }
      c.lineTo(-40, H + 40); c.closePath(); c.fill();
      c.restore();
    },
    // Page turn: a hard diagonal fold sweeping across.
    pageTurn: function (c, W, H, u) {
      const p = E.inOutQuart(clamp(u)), x = lerp(-H, W + H, p);
      c.save();
      c.beginPath(); c.moveTo(x, H + 40); c.lineTo(x + H + 40, -40); c.lineTo(-40, -40); c.lineTo(-40, H + 40); c.closePath();
      c.fillStyle = '#f0e9d9'; c.fill();
      c.strokeStyle = 'rgba(70,52,28,0.35)'; c.lineWidth = 2;
      c.beginPath(); c.moveTo(x, H + 40); c.lineTo(x + H + 40, -40); c.stroke();
      c.restore();
    },
    // Iris: a circular print mask closing then opening.
    iris: function (c, W, H, u, o) {
      const half = clamp(u < 0.5 ? u * 2 : (1 - u) * 2);
      const R = Math.hypot(W, H) * 0.62 * (1 - E.inOutCubic(half));
      c.save();
      c.fillStyle = (o && o.color) || '#f0e9d9';
      c.beginPath(); c.rect(0, 0, W, H);
      c.arc(W / 2, H / 2, Math.max(0, R), 0, TAU, true);
      c.fill('evenodd');
      c.restore();
    },
    // Shutter: horizontal paper bands closing.
    shutter: function (c, W, H, u, o) {
      const n = (o && o.bands) || 7, p = clamp(u < 0.5 ? u * 2 : (1 - u) * 2);
      const bh = H / n, k = E.inOutCubic(p) * bh;
      c.save(); c.fillStyle = (o && o.color) || '#f0e9d9';
      for (let i = 0; i < n; i++) c.fillRect(0, i * bh + (bh - k) / 2, W, k);
      c.restore();
    },
    // Flash: a single bright frame, like a camera firing.
    flash: function (c, W, H, u) {
      const k = sin(PI * clamp(u));
      if (k <= 0.002) return;
      c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = k * 0.8;
      c.fillStyle = '#fff8e8'; c.fillRect(0, 0, W, H); c.restore();
    },
    // Ink bleed: dark ink blooms from the centre then clears.
    inkBleed: function (c, W, H, u, o) {
      const k = sin(PI * clamp(u));
      if (k <= 0.002) return;
      const g = c.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, Math.hypot(W, H) * 0.6);
      g.addColorStop(0, `rgba(26,24,22,${k * 0.92})`);
      g.addColorStop(0.55, `rgba(26,24,22,${k * 0.55})`);
      g.addColorStop(1, 'rgba(26,24,22,0)');
      c.save(); c.fillStyle = g; c.fillRect(0, 0, W, H); c.restore();
    },
  };
  M.transitions = TRANS;
  M.transitionNames = Object.keys(TRANS);

  // ---------------------------------------------------------------------------
  // 7. HIGH-LEVEL RUNNERS
  // ---------------------------------------------------------------------------

  // Entry transform for an element at absolute time t.
  // spec: { move, at, dur, ease, steps, dist, spin, dir, seed }
  M.enter = function (spec, t) {
    const dur = spec.dur || 0.34;
    let u = clamp(((spec.steps === false ? t : M.quant(t, spec.fps || 12)) - spec.at) / dur);
    if (u <= 0) return { ...ID(), alpha: 0 };
    if (spec.ease && E[spec.ease]) u = E[spec.ease](u);
    const fn = ENTRY[spec.move] || ENTRY.drop;
    return fn(u, spec);
  };

  // Exit transform. spec: { move, at, dur, ease, dist, spin, dir }
  M.exit = function (spec, t) {
    const dur = spec.dur || 0.3;
    let u = clamp((t - spec.at) / dur);
    if (u <= 0) return ID();
    if (spec.ease && E[spec.ease]) u = E[spec.ease](u);
    const fn = EXIT[spec.move] || EXIT.fadeOut;
    return fn(u, spec);
  };

  // Looping emphasis. spec: { move, from, period, amt, cycles }
  M.emphasise = function (spec, t) {
    if (t < spec.from) return ID();
    const period = spec.period || 1.0;
    const elapsed = t - spec.from;
    if (spec.cycles && elapsed > spec.cycles * period) return ID();
    const fn = EMPH[spec.move] || EMPH.breathe;
    return fn((elapsed % period) / period, spec);
  };

  // Full element transform: entry, then emphasis, then exit, composed.
  M.element = function (spec, t) {
    let tf = M.enter(spec, t);
    if (spec.emphasis) tf = M.compose(tf, M.emphasise(Object.assign({ from: spec.at + (spec.dur || 0.34) }, spec.emphasis), t));
    if (spec.exit) tf = M.compose(tf, M.exit(spec.exit, t));
    return tf;
  };

  // Stepped time quantiser (12 fps hand-animated feel).
  M.quant = (t, fps) => Math.floor(t * (fps || 12) + 1e-6) / (fps || 12);

  // Stagger helper: nth element's start time.
  M.stagger = (base, i, step) => base + i * (step == null ? 0.08 : step);

  // Deterministic pick from a list, keyed by any integer (no Math.random).
  M.pick = function (list, key) {
    let h = 2166136261 ^ (key >>> 0);
    h = Math.imul(h ^ (h >>> 13), 16777619);
    return list[(h >>> 0) % list.length];
  };

  // Curated rotations so consecutive beats never repeat a move.
  M.ENTRY_ROTATION = [
    'slideLeft', 'drop', 'slideRight', 'stackLand', 'zoomSnap', 'deckShuffle', 'pinboard',
    'flutterIn', 'tumbleIn', 'pasteDown', 'rollInLeft', 'cornerPeel', 'dollyIn', 'tearOn',
    'clipPin', 'swingIn', 'slideDiagBL', 'developPrint', 'rollInRight', 'tapeHinge'
  ];
  M.HEADLINE_ROTATION = [
    'stampDown', 'slideDown', 'popIn', 'scaleX', 'cardFlip', 'zoomSnap', 'tearOn', 'foldOpen',
    'fadeDown', 'spinIn', 'pasteDown', 'whipIn'
  ];
  M.TRANSITION_ROTATION = ['whip', 'sheetUp', 'tearWipe', 'pageTurn', 'shutter', 'iris', 'flash', 'inkBleed'];

  // Counts, used by the quality check and the README.
  M.stats = {
    entries: Object.keys(ENTRY).length,
    emphasis: Object.keys(EMPH).length,
    exits: Object.keys(EXIT).length,
    transitions: Object.keys(TRANS).length,
    easings: Object.keys(E).length,
    get total() { return this.entries + this.emphasis + this.exits + this.transitions; }
  };
})();
