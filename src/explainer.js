(function () {
  const PAL = COLLAGE.PAL;
  let TL = null, AS = null;
  const SPRITE_CACHE = {};
  window.initExplainer = function (timeline, assets) { TL = timeline; AS = assets; window.DURATION = timeline.duration; };

  const beatAt = (t) => {
    for (let i = 0; i < TL.beats.length; i++) { const b = TL.beats[i]; if (t >= b.in && t < b.out) return { b, i }; }
    return { b: TL.beats[TL.beats.length - 1], i: TL.beats.length - 1 };
  };

  function photoSprite(p, k) {
    const ck = p.id + '|' + p.w + 'x' + p.h + '|' + (p.treatment ? JSON.stringify(p.treatment) : k);
    if (SPRITE_CACHE[ck]) return SPRITE_CACHE[ck];
    const img = AS && AS.images && AS.images[p.id];
    const spr = img
      ? PHOTO.print(p.id, img, p.w, p.h, p.treatment || { seed: 20 + k, torn: [0, 1, 1, 0] })
      : COLLAGE.makePrint(PHOTO.fallback(p.id, p.w, p.h, 20 + k), 20 + k);
    SPRITE_CACHE[ck] = spr;
    return spr;
  }

  function headlineSprite(b) {
    const maxW = LAYOUT.SAFE.w - 110;
    const font = b.number ? LAYOUT.numberFont(b.headline.text, maxW) : LAYOUT.headlineFont(b.headline.text, maxW);
    const ck = 'head|' + b.index + '|' + b.headline.text + '|' + font;
    if (SPRITE_CACHE[ck]) return SPRITE_CACHE[ck];
    const spr = COLLAGE.makeStrip(b.headline.text, font, {
      bg: b.headline.invert ? PAL.INK : PAL.CARD,
      fg: b.headline.invert ? PAL.CARD : PAL.INK,
      torn: b.headline.torn || [0, 1, 0, 1],
      seed: 40 + b.index,
      hl: b.highlight || null
    });
    SPRITE_CACHE[ck] = spr;
    return spr;
  }

  function applyElementMotion(c, spec, t) {
    if (window.MOTION) {
      const tf = MOTION.element(spec, t);
      MOTION.apply(c, tf);
      return tf.alpha;
    }
    const u = H.clamp((COLLAGE.q12(t) - spec.at) / (spec.dur || 0.34));
    const a = H.ease.back(u);
    c.translate(0, H.lerp(-240, 0, a));
    c.scale(H.lerp(.72, 1, a), H.lerp(.72, 1, a));
    c.globalAlpha *= H.clamp(a * 2);
    return H.clamp(a * 2);
  }

  function drawPhotos(c, b, t) {
    (b.photos || []).forEach((p, k) => {
      const alphaProbe = (t - p.at) / (p.dur || .42);
      if (alphaProbe < -0.02) return;
      const spr = photoSprite(p, k);
      c.save();
      c.translate(p.x, p.y);
      c.rotate(p.rot || 0);
      const alpha = applyElementMotion(c, {
        move: p.move || b.entry || 'drop',
        at: p.at,
        dur: p.dur || (k ? .42 : .48),
        ease: p.ease || 'outCubic',
        dist: p.dist || (k ? 190 : 330),
        spin: p.spin == null ? (k ? .08 : .12) : p.spin,
        dir: p.dir || (b.index % 2 ? -1 : 1),
        emphasis: p.emphasis || (k ? null : { move: 'driftFloat', period: 4.8, amt: 2.6, cycles: 2 })
      }, t);
      if (alpha > 0) COLLAGE.drawSpr(c, spr);
      // Tape appears after the photo settles, with its own paste motion.
      if (p.tape) {
        p.tape.forEach((tp, j) => {
          c.save();
          c.translate(tp[0], tp[1]);
          const tapeAlpha = applyElementMotion(c, { move: 'pasteDown', at: p.at + .14 + j * .07, dur: .22, dist: 30, spin: tp[2] * .6 }, t);
          if (tapeAlpha > 0) COLLAGE.tape(c, 0, 0, 92, 32, tp[2], 70 + j + k + b.index);
          c.restore();
        });
      }
      c.restore();
    });
  }

  function drawHeadline(c, b, t) {
    if (!b.headline) return;
    if (t < b.headline.at - .05) return;
    const spr = headlineSprite(b);
    c.save();
    c.translate(b.headline.x, b.headline.y);
    c.rotate(b.headline.rot || 0);
    const isNumber = !!b.number;
    const isTakeaway = b.index === TL.beats.length - 1;
    const move = b.headline.move || (isNumber ? 'stampDown' : isTakeaway ? 'cardFlip' : (MOTION ? MOTION.HEADLINE_ROTATION[b.index % MOTION.HEADLINE_ROTATION.length] : 'stampDown'));
    applyElementMotion(c, {
      move,
      at: b.headline.at,
      dur: isNumber ? .34 : .38,
      ease: 'outBack',
      dist: isNumber ? 90 : 180,
      spin: isNumber ? .05 : .10,
      dir: b.index % 2 ? -1 : 1,
      emphasis: isNumber ? { move: 'pulse', period: 1.8, amt: .012, cycles: 2 } : null
    }, t);
    COLLAGE.drawSpr(c, spr);
    if (spr.hl && b.highlight_at != null) {
      const prog = H.clamp((t - b.highlight_at) / Math.max(.32, b.highlight_dur || .45));
      COLLAGE.hilite(c, spr.hl, prog, 90 + b.index);
    }
    c.restore();
  }

  function drawSublabel(c, b, t) {
    if (!b.sublabel) return;
    if (t < b.sublabel.at - .04) return;
    const ck = 'sub|' + b.index + '|' + b.sublabel.text;
    if (!SPRITE_CACHE[ck]) {
      const f = LAYOUT.labelFont();
      SPRITE_CACHE[ck] = COLLAGE.makeStrip(b.sublabel.text.toUpperCase(), f, { bg: PAL.NEWS, seed: 80 + b.index, padX: 11, padY: 5 });
    }
    const spr = SPRITE_CACHE[ck];
    c.save();
    c.translate(b.sublabel.x, b.sublabel.y);
    applyElementMotion(c, { move: b.sublabel.move || 'tearOn', at: b.sublabel.at, dur: .30, dist: 80, spin: .02 }, t);
    COLLAGE.drawSpr(c, spr);
    c.restore();
  }

  function drawMarks(c, b, t) {
    (b.arrows || []).forEach((ar) => {
      const prog = H.clamp((t - ar.at) / ar.dur);
      const pts = COLLAGE.quadPts(ar.a[0], ar.a[1], ar.c[0], ar.c[1], ar.b[0], ar.b[1], 32);
      COLLAGE.inkArrow(c, pts, prog, 2.6, PAL.INK);
    });
    if (b.ring) {
      const prog = H.clamp((t - b.ring.at) / b.ring.dur);
      COLLAGE.marker(c, COLLAGE.loopPts(b.ring.x, b.ring.y, b.ring.rx, b.ring.ry, 12 + b.index), prog, PAL.RED, 7);
    }
  }

  function drawEpisodeTag(c, t) {
    const { b } = beatAt(t);
    if (!b) return;
    const ck = 'etag|' + b.id;
    if (!SPRITE_CACHE[ck]) {
      const lbl = b.id.replace(/_/g, ' ').toUpperCase();
      SPRITE_CACHE[ck] = COLLAGE.makeStrip(lbl, '400 22px "Oswald"', { bg: PAL.RED, fg: '#f3efe5', seed: 200 + b.index, padX: 10, padY: 5 });
    }
    const spr = SPRITE_CACHE[ck];
    c.save();
    c.globalAlpha = .88;
    c.translate(LAYOUT.SAFE.x + LAYOUT.SAFE.w - spr.w / 2 - 8, LAYOUT.SAFE.y + spr.h / 2 + 4);
    applyElementMotion(c, { move: 'pasteDown', at: b.in + .18, dur: .28, dist: 24, spin: .02 }, t);
    COLLAGE.drawSpr(c, spr);
    c.restore();
  }

  function drawTransition(c, W, H_, t) {
    if (!TL.transitionAt || !window.MOTION) return false;
    const tr = TL.transitionAt(t);
    if (!tr) return false;
    const fn = MOTION.transitions[tr.name] || MOTION.transitions.whip;
    fn(c, W, H_, tr.prog, { dir: tr.dir, seed: tr.seed, color: '#f0e9d9' });
    return tr.prog > .48 && tr.prog < .52;
  }

  window.explainer = function (c, W, H_, t) {
    const { b } = beatAt(t);
    const cam = TL.camera ? TL.camera(t) : { x: 0, y: 0, z: 1 };
    COLLAGE.paperGround(c, W, H_, cam.x, cam.y);

    c.save(); LAYOUT.camera(c, cam, .30); drawPhotos(c, b, t); c.restore();
    c.save(); LAYOUT.camera(c, cam, .78); drawHeadline(c, b, t); drawSublabel(c, b, t); drawMarks(c, b, t); c.restore();

    LAYOUT.header(c, TL.header || TL.title, t);
    drawEpisodeTag(c, t);

    drawTransition(c, W, H_, t);
    COLLAGE.finish(c, W, H_, t, (window.PROJECT || {}).style);
  };
})();
