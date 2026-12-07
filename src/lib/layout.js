(function () {
  const L = (window.LAYOUT = {});
  const MIN = { headline: 48, label: 30, number: 72, header: 30 };
  L.MIN = MIN;
  L.SAFE = { x: 64, y: 44, w: 1152, h: 632 };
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
    c.save(); c.font = L.headerFont(); c.fillStyle = 'rgba(26,24,22,0.62)';
    c.fillText(String(text || '').toUpperCase(), L.SAFE.x, L.SAFE.y + 4);
    c.fillRect(L.SAFE.x, L.SAFE.y + 14, COLLAGE.measure(L.headerFont(), String(text || '').toUpperCase()).width, 1.4);
    c.restore();
  };
})();
