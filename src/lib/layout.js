(function () {
  const L = (window.LAYOUT = {});
  const MIN = { headline: 48, label: 30, number: 72, header: 30 };
  L.MIN = MIN;
  L.SAFE = { x: 54, y: 42, w: 1172, h: 632 };
  L.fitFont = function (text, family, maxW, startPx, minPx) {
    let px = startPx;
    while (px > minPx) {
      const f = `400 ${px}px ${family}`;
      if (COLLAGE.measure(f, text).width <= maxW) return f;
      px -= 2;
    }
    return `400 ${minPx}px ${family}`;
  };
  L.headlineFont = (text, maxW) => L.fitFont(text, '"Anton"', maxW, 108, MIN.headline);
  L.numberFont = (text, maxW) => L.fitFont(text, '"Anton"', maxW, 170, MIN.number);
  L.labelFont = () => `700 ${MIN.label}px "Oswald"`;
  L.headerFont = () => `400 ${MIN.header}px "Oswald"`;
  L.camera = function (c, cam, depth) {
    const k = 0.35 + depth * 0.65;
    c.translate(-cam.x * k, -cam.y * k);
    const s = 1 + (cam.z - 1) * k;
    c.translate(640, 360); c.scale(s, s); c.translate(-640, -360);
  };
  L.header = function (c, text) {
    c.save(); c.font = L.headerFont(); c.fillStyle = 'rgba(26,24,22,0.57)';
    const s = String(text || '').toUpperCase(); c.fillText(s, L.SAFE.x, L.SAFE.y + 4);
    c.fillRect(L.SAFE.x, L.SAFE.y + 14, Math.min(470, COLLAGE.measure(L.headerFont(), s).width), 1.4);
    c.restore();
  };
  // Bounds helpers used by the debug overlay and layout validation.
  L.photoBounds = (p) => ({ x:p.x-p.w/2-22, y:p.y-p.h/2-22, w:p.w+44, h:p.h+44 });
  L.headBounds = (h, number) => {
    const size = number ? 178 : 104, w = Math.min(660, Math.max(250, String(h.text||'').length * size * .52));
    return { x:h.x-w/2, y:h.y-size*.62, w, h:size*.9 };
  };
  L.overlap = (a,b,pad=0) => !(a.x+a.w+pad<b.x || b.x+b.w+pad<a.x || a.y+a.h+pad<b.y || b.y+b.h+pad<a.y);
})();
