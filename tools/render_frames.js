#!/usr/bin/env node
// Deterministic frame renderer: loads src/index.html?mode=render, calls window.seek(i/fps),
// reads the canvas pixels directly (toDataURL, faster than element screenshots) and writes PNGs.
// Flags: --out DIR  --fps N  --resume (skip frames already on disk; safe because frames are pure functions of t)
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
const flag = (n) => process.argv.includes('--' + n);

(async () => {
  const root = path.resolve(__dirname, '..');
  const out = path.resolve(root, arg('out', 'output/frames'));
  const fps = Number(arg('fps', '30'));
  const resume = flag('resume');
  const html = path.join(root, 'src/index.html');
  if (!fs.existsSync(html)) throw new Error(`Missing ${html}`);
  fs.mkdirSync(out, { recursive: true });

  const args = [
    '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    '--allow-file-access-from-files', '--font-render-hinting=none',
    '--force-color-profile=srgb', '--disable-gpu-vsync', '--hide-scrollbars',
  ];

  let browser = null, lastErr = null;
  for (const mode of ['shell', true]) {
    try {
      browser = await puppeteer.launch({ headless: mode, args, protocolTimeout: 300000 });
      console.log(`Chrome launched (headless=${mode})`);
      break;
    } catch (e) {
      lastErr = e;
      console.warn(`Launch with headless=${mode} failed: ${String(e.message || e).split('\n')[0]}`);
    }
  }
  if (!browser) {
    const msg = String((lastErr && lastErr.message) || lastErr);
    const lib = (msg.match(/shared libraries: (\S+?):/) || [])[1];
    if (lib) {
      console.error(`\nChrome cannot start: missing system library ${lib}.`);
      console.error('Fix in Colab:  !bash tools/install_chrome_deps.sh && bash tools/check_chrome.sh');
      console.error('Then re-run this cell.\n');
    }
    throw lastErr;
  }

  const page = await browser.newPage();
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warn') console.log('[browser]', m.type(), m.text()); });
  page.on('pageerror', (e) => console.error('[pageerror]', e.stack || e.message));
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
  await page.goto('file://' + html + '?mode=render', { waitUntil: 'networkidle0', timeout: 120000 });
  await page.waitForFunction('document.body.dataset.ready === "1"', { timeout: 120000 });

  const info = await page.evaluate(() => {
    const cv = document.getElementById('cv');
    return { duration: Number(window.DURATION || 0), seek: typeof window.seek === 'function', w: cv ? cv.width : 0, h: cv ? cv.height : 0 };
  });
  if (!info.seek) throw new Error('window.seek(t) is not defined');
  if (!(info.duration > 0)) throw new Error(`Invalid window.DURATION: ${info.duration}`);
  if (!info.w) throw new Error('Canvas #cv not found');
  if (info.w !== 1920 || info.h !== 1080) console.warn(`WARN canvas is ${info.w}x${info.h}, expected 1920x1080`);

  const frames = Math.max(1, Math.ceil(info.duration * fps));
  console.log(`Rendering ${frames} frames (${info.duration.toFixed(3)}s @ ${fps}fps, ${info.w}x${info.h}) to ${out}${resume ? ' [resume]' : ''}`);

  const t0 = Date.now();
  let done = 0, skipped = 0;
  for (let i = 0; i < frames; i++) {
    const file = path.join(out, `frame_${String(i).padStart(5, '0')}.png`);
    if (resume && fs.existsSync(file) && fs.statSync(file).size > 1000) { skipped++; continue; }
    const url = await page.evaluate((t) => { window.seek(t); return document.getElementById('cv').toDataURL('image/png'); }, i / fps);
    fs.writeFileSync(file, Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
    done++;
    if (done % 60 === 0 || i === frames - 1) {
      const el = (Date.now() - t0) / 1000, rate = done / el, left = (frames - i - 1) / Math.max(rate, 1e-6);
      console.log(`${i + 1}/${frames}  ${rate.toFixed(1)} fps  ETA ${Math.round(left)}s`);
    }
  }
  await browser.close();

  // remove stale frames left over from a longer previous timeline
  for (const f of fs.readdirSync(out)) {
    const m = f.match(/^frame_(\d{5})\.png$/);
    if (m && Number(m[1]) >= frames) fs.unlinkSync(path.join(out, f));
  }
  const made = fs.readdirSync(out).filter((x) => /^frame_\d{5}\.png$/.test(x)).length;
  if (made !== frames) throw new Error(`Expected ${frames} frames, found ${made}`);
  console.log(`Wrote ${done} frames (${skipped} reused). Total ${made} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
})().catch((e) => { console.error(e.stack || e.message || e); process.exit(1); });
