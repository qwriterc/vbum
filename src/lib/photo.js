(function () {
  const P = (window.PHOTO = {});
  const C = {};
  P.cover = function (c, img, w, h, fx = 0.5, fy = 0.45) {
    const s = Math.max(w / img.width, h / img.height);
    const dw = img.width * s, dh = img.height * s;
    c.drawImage(img, (w - dw) * fx, (h - dh) * fy, dw, dh);
  };
  P.treat = function (img, w, h, key, o = {}) {
    const ck = key + '|' + w + 'x' + h + '|' + JSON.stringify(o);
    if (C[ck]) return C[ck];
    const cell = o.cell || 4, mix = o.mix == null ? 0.36 : o.mix, con = o.con || 1.26, seed = o.seed || 7;
    const a = H.layer(w, h), ac = a.getContext('2d');
    ac.filter = 'grayscale(1) contrast(1.05)'; P.cover(ac, img, w, h, o.fx, o.fy); ac.filter = 'none';
    const b = H.layer(w, h), bc = b.getContext('2d', { willReadFrequently: true });
    bc.filter = `blur(${o.blur == null ? 0.9 : o.blur}px)`; bc.drawImage(a, 0, 0); bc.filter = 'none';
    const im = bc.getImageData(0, 0, w, h), d = im.data, r = H.rng(seed);
    const ink = [30,27,25], pap = [238,231,214], ca = Math.cos(0.785), sa = Math.sin(0.785);
    for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
      const k = (py * w + px) * 4, u = px / w - 0.5, v = py / h - 0.5;
      let L = d[k] / 255; L *= 1 - (u * u + v * v) * 1.05; L += (r() + r() + r() - 1.5) * 0.10; L = H.clamp((L - 0.5) * con + 0.5 + (o.lift || 0));
      const D = 1 - L, rx = px * ca + py * sa, ry = -px * sa + py * ca, gx = (Math.floor(rx / cell) + 0.5) * cell, gy = (Math.floor(ry / cell) + 0.5) * cell;
      const dot = H.clamp(cell * 0.74 * Math.sqrt(D) - Math.hypot(rx - gx, ry - gy) + 0.6), cov = dot * (1 - mix) + D * mix;
      d[k] = pap[0] + (ink[0] - pap[0]) * cov; d[k+1] = pap[1] + (ink[1] - pap[1]) * cov; d[k+2] = pap[2] + (ink[2] - pap[2]) * cov;
    }
    bc.putImageData(im, 0, 0);
    for (let i = 0; i < (w*h)/2600; i++) { bc.fillStyle = r() < .6 ? 'rgba(245,240,228,.8)' : 'rgba(20,18,16,.5)'; bc.beginPath(); bc.ellipse(r()*w, r()*h, .5+r()*1.2, .5+r()*1.0, 0, 0, Math.PI*2); bc.fill(); }
    C[ck] = b; return b;
  };
  P.print = function (id, img, w, h, o = {}) { const ck = 'print|' + id + '|' + w + 'x' + h + '|' + JSON.stringify(o); if (C[ck]) return C[ck]; const treated = P.treat(img, w, h, id, o); C[ck] = COLLAGE.makePrint(treated, o.seed || 31, o.torn || [0,1,1,0], o.border == null ? 13 : o.border, o.amp || 7); return C[ck]; };
  P.fallback = function (label, w, h, seed) { const cv = H.layer(w,h), c = cv.getContext('2d'); c.fillStyle='#d8d2c2'; c.fillRect(0,0,w,h); const nz=H.makeNoise(seed); c.fillStyle='rgba(40,36,30,.75)'; c.beginPath(); for(let x=0;x<=w;x+=6){ const y=h*.62+nz.fbm2(x*.01,seed,3)*h*.18; x?c.lineTo(x,y):c.moveTo(x,y); } c.lineTo(w,h); c.lineTo(0,h); c.closePath(); c.fill(); c.fillStyle='#1a1816'; c.font='400 15px "Oswald"'; c.fillText(String(label).toUpperCase(),12,24); return cv; };
})();
