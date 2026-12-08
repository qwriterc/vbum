(function () {
  const PAL = COLLAGE.PAL;
  let TL = null, AS = null;
  const SPRITE_CACHE = {};
  window.initExplainer = function (timeline, assets) { TL = timeline; AS = assets; window.DURATION = timeline.duration; };

  const beatAt = (t) => {
    for (let i = 0; i < TL.beats.length; i++) { const b = TL.beats[i]; if (t >= b.in && t < b.out) return { b, i }; }
    return { b: TL.beats[TL.beats.length - 1], i: TL.beats.length - 1 };
  };

  const q = COLLAGE.q12;
  const arrive = (t, t0, dur) => { const u = H.clamp((q(t) - t0) / dur); return H.ease.back(u); };

  // 7 entry animations. Each returns {dx,dy,angle,scale} offsets relative to the placed element.
  function entryOffset(entry, t, t0, px, py) {
    const dur = 0.34, u = H.ease.out(H.clamp((q(t) - t0) / dur));
    switch (entry || 'drop') {
      case 'slide_left':  return { dx: H.lerp(-330, 0, u), dy: H.lerp(28, 0, u), da: H.lerp(.06, 0, u), ds: H.lerp(.82, 1, u) };
      case 'slide_right': return { dx: H.lerp(330, 0, u), dy: H.lerp(-20, 0, u), da: H.lerp(-.06, 0, u), ds: H.lerp(.82, 1, u) };
      case 'push_up':     return { dx: 0, dy: H.lerp(240, 0, u), da: H.lerp(-.03, 0, u), ds: H.lerp(.88, 1, u) };
      case 'snap_zoom':   return { dx: H.lerp(70, 0, u), dy: H.lerp(50, 0, u), da: 0, ds: H.lerp(.62, 1, u) };
      case 'deck_shuffle':return { dx: H.lerp(-140, 0, u), dy: H.lerp(100, 0, u), da: H.lerp(.12, 0, u), ds: H.lerp(.78, 1, u) };
      case 'pinboard':    return { dx: H.lerp(70, 0, u), dy: H.lerp(-200, 0, u), da: H.lerp(-.09, 0, u), ds: H.lerp(.9, 1, u) };
      default:            return { dx: 0, dy: H.lerp(-240, 0, u), da: H.lerp(.07, 0, u), ds: H.lerp(.72, 1, u) };
    }
  }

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

  function drawPhotos(c, b, t) {
    (b.photos || []).forEach((p, k) => {
      const { dx, dy, da, ds } = entryOffset(p.move || b.entry, t, p.at, p.x, p.y);
      const alpha = H.clamp((q(t) - p.at) / 0.28 * 1.5);
      if (alpha <= 0) return;
      const spr = photoSprite(p, k);
      c.save();
      c.globalAlpha = Math.min(1, alpha);
      c.translate(p.x + dx, p.y + dy);
      c.rotate(p.rot + da);
      c.scale(ds, ds);
      COLLAGE.drawSpr(c, spr);
      // tape strips
      if (p.tape) {
        const ta = H.clamp((q(t) - p.at - .12) / .22);
        p.tape.forEach((tp, j) => {
          const tj = H.clamp((q(t) - p.at - .14 - j * .08) / .22);
          if (tj > .02) COLLAGE.tape(c, tp[0] * tj, tp[1], Math.max(0, 90 * tj), 32, tp[2], 70 + j + k + b.index);
        });
      }
      c.restore();
    });
  }

  function drawHeadline(c, b, t) {
    if (!b.headline) return;
    const a = arrive(t, b.headline.at, 0.28); if (a <= 0) return;
    const spr = headlineSprite(b);
    c.save();
    c.translate(b.headline.x, H.lerp(b.headline.y - 46, b.headline.y, a));
    c.rotate(H.lerp(-0.06, b.headline.rot || -0.012, a));
    c.globalAlpha = H.clamp(a * 2.2);
    c.scale(H.lerp(.92, 1, a), H.lerp(.92, 1, a));
    COLLAGE.drawSpr(c, spr);
    if (spr.hl && b.highlight_at != null) {
      const prog = H.clamp((t - b.highlight_at) / Math.max(.32, b.highlight_dur || .45));
      COLLAGE.hilite(c, spr.hl, prog, 90 + b.index);
    }
    c.restore();
  }

  function drawSublabel(c, b, t) {
    if (!b.sublabel) return;
    const a = arrive(t, b.sublabel.at, .22); if (a <= 0) return;
    // Draw on a card strip so it matches the editorial medium.
    const ck = 'sub|' + b.index + '|' + b.sublabel.text;
    if (!SPRITE_CACHE[ck]) {
      const f = LAYOUT.labelFont();
      SPRITE_CACHE[ck] = COLLAGE.makeStrip(b.sublabel.text.toUpperCase(), f, { bg: PAL.NEWS, seed: 80 + b.index, padX: 11, padY: 5 });
    }
    const spr = SPRITE_CACHE[ck];
    c.save(); c.globalAlpha = H.clamp(a * 2.5);
    c.translate(b.sublabel.x, H.lerp(b.sublabel.y + 14, b.sublabel.y, a));
    COLLAGE.drawSpr(c, spr); c.restore();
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

  // Persistent scene title panel (top-right, editorial style).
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
    COLLAGE.drawSpr(c, spr);
    c.restore();
  }

  window.explainer = function (c, W, H_, t) {
    const { b } = beatAt(t);
    const cam = TL.camera ? TL.camera(t) : { x: 0, y: 0, z: 1 };
    COLLAGE.paperGround(c, W, H_, cam.x, cam.y);

    // Scene-change whip centred in the gap before each new scene.
    if (TL.whipAt) {
      const w = TL.whipAt(t);
      if (w && w.prog < .5) {
        // leading half: blur out current, skip deeper draw
        COLLAGE.whip(c, W, H_, w.prog * 2, w.dir);
        COLLAGE.finish(c, W, H_, t, (window.PROJECT || {}).style);
        return;
      } else if (w) {
        COLLAGE.whip(c, W, H_, (1 - w.prog) * 2, -w.dir);
      }
    }

    c.save(); LAYOUT.camera(c, cam, .30); drawPhotos(c, b, t); c.restore();
    c.save(); LAYOUT.camera(c, cam, .78); drawHeadline(c, b, t); drawSublabel(c, b, t); drawMarks(c, b, t); c.restore();

    LAYOUT.header(c, TL.header || TL.title, t);
    drawEpisodeTag(c, t);

    COLLAGE.finish(c, W, H_, t, (window.PROJECT || {}).style);
  };
})();
