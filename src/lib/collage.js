(function () {
  const TAU = Math.PI * 2;
  const K = (window.COLLAGE = {});
  const C = {};
  const PAL = { PAPER:'#f0e9d9', INK:'#1a1816', RED:'#b8483a', CARD:'#f5f1e7', NEWS:'#e9e1cb' };
  K.PAL = PAL;
  const NZ = () => C.nz || (C.nz = H.makeNoise(4242));
  K.q12 = (t) => Math.floor(t * 12 + 1e-6) / 12;
  const pathPoly = K.pathPoly = (c, p) => { c.beginPath(); c.moveTo(p[0][0], p[0][1]); for (let i = 1; i < p.length; i++) c.lineTo(p[i][0], p[i][1]); c.closePath(); };
  const measure = K.measure = (font, s) => { const m = C.m || (C.m = H.layer(8, 8).getContext('2d')); m.font = font; return m.measureText(s); };
  K.edgePoly = function (w, h, torn, seed, amp = 5) {
    const nz = NZ(), r = H.rng(seed);
    const cs = [[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]].map(([x,y]) => [x + (r()-0.5)*4, y + (r()-0.5)*4]);
    const out = [];
    for (let e = 0; e < 4; e++) {
      const [ax, ay] = cs[e], [bx, by] = cs[(e + 1) % 4];
      const len = Math.hypot(bx - ax, by - ay), dx = (bx - ax) / len, dy = (by - ay) / len;
      if (!torn[e]) { out.push([ax, ay]); continue; }
      const o = seed * 0.37 + e * 11.3;
      for (let d = 0; d < len; d += 2.5) {
        const fade = Math.min(1, d / 10, (len - d) / 10);
        const off = (nz.fbm2(o + d * 0.021, o * 0.5, 4) * amp * 1.7 + (r() - 0.5) * amp * 0.3 - amp * 0.25) * fade;
        out.push([ax + dx * d + dy * off, ay + dy * d - dx * off]);
      }
    }
    return out;
  };
  K.sprite = function (w, h, pad, paint) { const cv = H.layer(Math.ceil(w + pad * 2), Math.ceil(h + pad * 2)), c = cv.getContext('2d'); c.translate(cv.width / 2, cv.height / 2); paint(c); return { cv, ox: cv.width / 2, oy: cv.height / 2, w, h }; };
  K.drawSpr = (c, s) => c.drawImage(s.cv, -s.ox, -s.oy);
  K.shadowFill = function (c, poly, col, sh = 1) {
    c.save(); c.shadowColor = `rgba(40,28,15,${0.4 * sh})`; c.shadowBlur = 15 * sh; c.shadowOffsetX = 4 * sh; c.shadowOffsetY = 8 * sh; pathPoly(c, poly); c.fillStyle = col; c.fill(); c.restore();
    c.save(); c.shadowColor = 'rgba(40,28,15,0.25)'; c.shadowBlur = 2; c.shadowOffsetY = 1; pathPoly(c, poly); c.fillStyle = col; c.fill(); c.restore();
  };
  const fibre = K.fibre = function () {
    if (C.fib) return C.fib;
    const W = 2000, Hh = 1100, cv = H.layer(W, Hh), c = cv.getContext('2d'), nz = NZ(), r = H.rng(31);
    c.fillStyle = '#fff'; c.fillRect(0, 0, W, Hh);
    const lo = H.layer(250, 138), lc = lo.getContext('2d'), im = lc.createImageData(250, 138);
    for (let y = 0; y < 138; y++) for (let x = 0; x < 250; x++) { const v = nz.fbm2(x * 0.05, y * 0.05, 4) * 0.6 + nz.n2(x * 0.3, y * 0.3) * 0.4; const k = (y * 250 + x) * 4, g = 244 + v * 22; im.data[k] = g; im.data[k+1] = g - 2; im.data[k+2] = g - 6; im.data[k+3] = 255; }
    lc.putImageData(im, 0, 0); c.imageSmoothingQuality = 'high'; c.drawImage(lo, 0, 0, W, Hh); c.lineCap = 'round';
    for (let i = 0; i < 2600; i++) { const x = r() * W, y = r() * Hh, a = r() * TAU, l = 4 + r() * 16; c.strokeStyle = r() < 0.55 ? `rgba(120,100,70,${0.05 + r() * 0.08})` : `rgba(255,255,255,${0.2 + r() * 0.3})`; c.lineWidth = 0.6 + r() * 0.7; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.cos(a + 0.4) * l * 0.5, y + Math.sin(a + 0.4) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke(); }
    for (let i = 0; i < 900; i++) { c.fillStyle = `rgba(80,60,40,${0.08 + r() * 0.2})`; c.fillRect(r() * W, r() * Hh, 0.8 + r() * 1.4, 0.8 + r() * 1.2); }
    return (C.fib = cv);
  };
  K.texture = function (c, poly, alpha, ox = 0, oy = 0) { c.save(); pathPoly(c, poly); c.clip(); c.globalCompositeOperation = 'multiply'; c.globalAlpha = alpha; c.drawImage(fibre(), -1000 + ox, -550 + oy); c.restore(); };
  K.makePrint = function (img, seed, torn = [0,1,1,0], border = 12, amp = 7) {
    const w = img.width + border * 2, h = img.height + border * 2;
    return K.sprite(w, h, 34, (c) => { const outer = K.edgePoly(w, h, torn, seed, amp); K.shadowFill(c, outer, '#f8f5ee'); K.texture(c, outer, 0.35, (seed * 13) % 400, (seed * 7) % 200); const inner = K.edgePoly(w - 7, h - 7, torn, seed, amp); c.save(); pathPoly(c, inner); c.clip(); c.beginPath(); c.rect(-img.width/2, -img.height/2, img.width, img.height); c.clip(); c.drawImage(img, -img.width/2, -img.height/2); c.restore(); c.strokeStyle = 'rgba(0,0,0,0.12)'; c.lineWidth = 1; c.strokeRect(-img.width/2, -img.height/2, img.width, img.height); });
  };
  K.makeStrip = function (text, font, o = {}) {
    const m = measure(font, text), tw = m.width, asc = m.actualBoundingBoxAscent, desc = Math.max(1, m.actualBoundingBoxDescent), px = asc / 0.72;
    const padX = o.padX == null ? px * 0.22 : o.padX, padY = o.padY == null ? px * 0.16 : o.padY, w = tw + padX * 2, h = asc + desc + padY * 2, base = -h/2 + padY + asc;
    const spr = K.sprite(w, h, 30, (c) => { const poly = K.edgePoly(w, h, o.torn || [0,0,0,0], o.seed || 1, o.amp || 4); K.shadowFill(c, poly, o.bg || PAL.CARD, o.sh == null ? 1 : o.sh); K.texture(c, poly, o.bg === PAL.INK ? 0.12 : 0.45, ((o.seed || 1) * 31) % 600, 0); c.fillStyle = o.fg || PAL.INK; c.font = font; c.fillText(text, -tw/2, base); });
    spr.base = base; spr.tw = tw; spr.asc = asc;
    if (o.hl) { const i = text.indexOf(o.hl); if (i >= 0) { const x0 = -tw/2 + measure(font, text.slice(0, i)).width, ww = measure(font, o.hl).width; spr.hl = [x0 - px * 0.07, base - asc * 0.92, ww + px * 0.14, asc * 1.02]; } }
    return spr;
  };
  K.hilite = function (c, rect, prog, seed) { if (!rect || prog <= 0) return; const [x,y,w,h] = rect, nz = NZ(), L = w * H.clamp(prog), o = seed * 1.7; c.save(); c.globalCompositeOperation = 'multiply'; c.beginPath(); c.moveTo(x, y); c.lineTo(x + L, y + nz.n2(o, 1) * h * 0.07); c.lineTo(x + L, y + h); c.lineTo(x, y + h); c.closePath(); c.fillStyle = 'rgba(255,226,38,0.84)'; c.fill(); c.restore(); };
  K.tape = function (c, x, y, w, h, rot, seed) { const r = H.rng(seed); c.save(); c.translate(x, y); c.rotate(rot); c.shadowColor = 'rgba(40,28,15,0.22)'; c.shadowBlur = 3; c.shadowOffsetY = 1.5; c.fillStyle = 'rgba(228,216,186,0.8)'; c.fillRect(-w/2, -h/2, w, h); c.shadowColor = 'transparent'; c.strokeStyle = 'rgba(255,255,255,0.22)'; for (let i=0;i<5;i++){ const yy=-h/2+r()*h; c.beginPath(); c.moveTo(-w/2,yy); c.lineTo(w/2,yy+(r()-.5)*2); c.stroke(); } c.restore(); };
  K.partial = function (c, pts, prog) { const n = pts.length - 1, f = H.clamp(prog) * n, k = Math.floor(f); c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i <= Math.min(k, n); i++) c.lineTo(pts[i][0], pts[i][1]); if (k < n) { const a = pts[k], b = pts[k+1], u = f-k; c.lineTo(a[0] + (b[0]-a[0])*u, a[1] + (b[1]-a[1])*u); } };
  K.marker = function (c, pts, prog, col = PAL.RED, lw = 7) { if (prog <= 0) return; c.save(); c.lineCap='round'; c.lineJoin='round'; c.strokeStyle=col; c.globalAlpha=.9; c.lineWidth=lw; K.partial(c, pts, prog); c.stroke(); c.restore(); };
  K.loopPts = function (cx, cy, rx, ry, seed) { const nz = NZ(), pts = [], a0 = -2.3 + (seed % 1); for (let i=0;i<=70;i++){ const u=i/70, a=a0+u*TAU*1.12, k=1+nz.n2(seed+u*3,2)*.06+u*.07; pts.push([cx+Math.cos(a)*rx*k, cy+Math.sin(a)*ry*k]); } return pts; };
  K.quadPts = function (ax, ay, cx, cy, bx, by, n = 32) { const p=[]; for(let i=0;i<=n;i++){ const u=i/n; p.push([(1-u)*(1-u)*ax+2*u*(1-u)*cx+u*u*bx,(1-u)*(1-u)*ay+2*u*(1-u)*cy+u*u*by]); } return p; };
  K.inkArrow = function (c, pts, prog, lw=2.8, col=PAL.INK) { if (prog <= 0) return; c.save(); c.strokeStyle=col; c.lineWidth=lw; c.lineCap='round'; c.lineJoin='round'; K.partial(c, pts, prog); c.stroke(); c.restore(); };
  const grainTiles = () => { if (C.gr) return C.gr; C.gr = [0,1,2,3].map((s) => { const cv=H.layer(256,256), c=cv.getContext('2d'), im=c.createImageData(256,256), r=H.rng(900+s); for(let i=0;i<im.data.length;i+=4){ const v=128+(r()+r()+r()-1.5)*150; im.data[i]=im.data[i+1]=im.data[i+2]=v; im.data[i+3]=255; } c.putImageData(im,0,0); return c.createPattern(cv,'repeat'); }); return C.gr; };
  K.paperGround = function (c, W, Hh, camX, camY) { c.save(); c.fillStyle=PAL.PAPER; c.fillRect(0,0,W,Hh); c.globalCompositeOperation='multiply'; c.globalAlpha=.5; c.drawImage(fibre(), -300+camX*.15, -180+camY*.15); c.restore(); };
  K.finish = function (c,W,Hh,t,cfg){ const g=cfg&&cfg.grain!=null?cfg.grain:.055, vg=cfg&&cfg.vignette!=null?cfg.vignette:.42, tiles=grainTiles(), idx=Math.floor(t*12)%4; c.save(); c.globalCompositeOperation='overlay'; c.globalAlpha=g; c.fillStyle=tiles[idx]; c.fillRect(0,0,W+256,Hh+256); c.restore(); c.save(); c.globalCompositeOperation='multiply'; c.globalAlpha=.10; c.fillStyle='#d8b47a'; c.fillRect(0,0,W,Hh); c.restore(); H.vignette(c,W,Hh,vg,'40,28,12'); };
  K.whip = function(c,W,Hh,prog,dir=1){ const k=Math.sin(Math.PI*H.clamp(prog)); if(k<=.001)return 0; c.save(); for(let i=1;i<=5;i++){ c.globalAlpha=.11*k; c.drawImage(c.canvas,dir*i*26*k,0); } c.restore(); return k; };
})();
