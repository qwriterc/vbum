(function () {
  const PAL = COLLAGE.PAL;
  let TL = null, AS = null;
  window.initExplainer = function (timeline, assets) { TL = timeline; AS = assets; window.DURATION = timeline.duration; };
  const beatAt = (t) => { for (let i = 0; i < TL.beats.length; i++) { const b = TL.beats[i]; if (t >= b.in && t < b.out) return { b, i }; } return { b: TL.beats[TL.beats.length - 1], i: TL.beats.length - 1 }; };
  const arrive = (t, t0, dur) => { const u = H.clamp((COLLAGE.q12(t) - t0) / dur); return H.ease.back(u); };
  function drawPhotos(c, b, t) {
    (b.photos || []).forEach((p, k) => {
      const a = arrive(t, p.at, 0.34); if (a <= 0) return;
      const img = AS.images[p.id];
      const spr = img ? PHOTO.print(p.id, img, p.w, p.h, p.treatment || { seed: 20 + k }) : COLLAGE.makePrint(PHOTO.fallback(p.id, p.w, p.h, 20 + k), 20 + k);
      c.save(); const x = H.lerp(p.from[0], p.x, a), y = H.lerp(p.from[1], p.y, a); c.translate(x, y); c.rotate(H.lerp(p.rot * 2.2, p.rot, a)); c.globalAlpha = H.clamp(a * 1.6); COLLAGE.drawSpr(c, spr); c.restore();
      if (p.tape) p.tape.forEach((tp, j) => { const ta = arrive(t, p.at + 0.12 + j * 0.06, 0.18); if (ta > .02) COLLAGE.tape(c, x + tp[0], y + tp[1], 92 * ta, 34, tp[2], 70 + j + k); });
    });
  }
  function drawHeadline(c, b, t) {
    if (!b.headline) return; const a = arrive(t, b.headline.at, 0.26); if (a <= 0) return;
    const maxW = LAYOUT.SAFE.w - 140, font = b.number ? LAYOUT.numberFont(b.headline.text, maxW) : LAYOUT.headlineFont(b.headline.text, maxW);
    const spr = COLLAGE.makeStrip(b.headline.text, font, { bg: b.headline.invert ? PAL.INK : PAL.CARD, fg: b.headline.invert ? PAL.CARD : PAL.INK, torn: b.headline.torn || [0,1,0,1], seed: 40 + b.index, hl: b.highlight || null });
    c.save(); c.translate(b.headline.x, H.lerp(b.headline.y - 54, b.headline.y, a)); c.rotate(H.lerp(-0.05, b.headline.rot || -0.012, a)); c.globalAlpha = H.clamp(a * 2); COLLAGE.drawSpr(c, spr);
    if (spr.hl && b.highlight_at != null) { const prog = H.clamp((t - b.highlight_at) / Math.max(.35, b.highlight_dur || .5)); COLLAGE.hilite(c, spr.hl, prog, 90 + b.index); }
    c.restore();
  }
  function drawSublabel(c, b, t) { if (!b.sublabel) return; const a = arrive(t, b.sublabel.at, .2); if (a <= 0) return; c.save(); c.globalAlpha = H.clamp(a * 2); c.font = LAYOUT.labelFont(); c.fillStyle = 'rgba(26,24,22,.86)'; c.fillText(b.sublabel.text.toUpperCase(), b.sublabel.x, H.lerp(b.sublabel.y + 10, b.sublabel.y, a)); c.restore(); }
  function drawMarks(c, b, t) { (b.arrows || []).forEach((ar) => { const prog = H.clamp((t - ar.at) / ar.dur); const pts = COLLAGE.quadPts(ar.a[0], ar.a[1], ar.c[0], ar.c[1], ar.b[0], ar.b[1], 30); COLLAGE.inkArrow(c, pts, prog, 3, PAL.INK); }); if (b.ring) { const prog = H.clamp((t - b.ring.at) / b.ring.dur); COLLAGE.marker(c, COLLAGE.loopPts(b.ring.x, b.ring.y, b.ring.rx, b.ring.ry, 12 + b.index), prog, PAL.RED, 7); } }
  window.explainer = function (c, W, H_, t) {
    const { b } = beatAt(t); const cam = TL.camera ? TL.camera(t) : { x: 0, y: 0, z: 1 };
    COLLAGE.paperGround(c, W, H_, cam.x, cam.y);
    c.save(); LAYOUT.camera(c, cam, .45); drawPhotos(c, b, t); c.restore();
    c.save(); LAYOUT.camera(c, cam, .9); drawHeadline(c, b, t); drawSublabel(c, b, t); drawMarks(c, b, t); c.restore();
    LAYOUT.header(c, TL.header || TL.title, t);
    const w = TL.whipAt && TL.whipAt(t); if (w) COLLAGE.whip(c, W, H_, w.prog, w.dir);
    COLLAGE.finish(c, W, H_, t, (window.PROJECT || {}).style);
  };
})();
