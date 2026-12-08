#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

function arg(n, d) {
  const i = process.argv.indexOf('--' + n);
  return i >= 0 ? process.argv[i + 1] : d;
}

(async () => {
  const root = path.resolve(__dirname, '..');
  const out = path.resolve(root, arg('out', 'output/frames'));
  const fps = Number(arg('fps', '30'));
  const html = path.join(root, 'src/index.html');

  if (!fs.existsSync(html)) {
    throw new Error(`Missing ${html}. The renderer expects src/index.html to expose #cv, window.seek(t), and window.DURATION.`);
  }
  fs.mkdirSync(out, { recursive: true });

  const browser = await puppeteer.launch({
    headless: 'new',
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--allow-file-access-from-files',
      '--font-render-hinting=none',
      '--force-color-profile=srgb',
    ],
  });

  const page = await browser.newPage();
  page.on('console', msg => console.log('[browser]', msg.type(), msg.text()));
  page.on('pageerror', err => console.error('[pageerror]', err.stack || err.message));

  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
  await page.goto('file://' + html + '?mode=render', { waitUntil: 'networkidle0', timeout: 120000 });
  await page.waitForFunction('document.body.dataset.ready === "1"', { timeout: 120000 });

  const duration = await page.evaluate(() => Number(window.DURATION || 0));
  if (!Number.isFinite(duration) || duration <= 0) throw new Error(`Invalid window.DURATION: ${duration}`);

  const hasSeek = await page.evaluate(() => typeof window.seek === 'function');
  if (!hasSeek) throw new Error('window.seek(t) is not defined in src/index.html');

  const canvas = await page.$('#cv');
  if (!canvas) throw new Error('Canvas #cv was not found in src/index.html');

  const frames = Math.max(1, Math.ceil(duration * fps));
  console.log(`Rendering ${frames} frames (${duration.toFixed(3)}s @ ${fps}fps) to ${out}`);

  for (let i = 0; i < frames; i++) {
    await page.evaluate(t => window.seek(t), i / fps);
    await canvas.screenshot({ path: path.join(out, `frame_${String(i).padStart(5, '0')}.png`) });
    if (i % 30 === 0 || i === frames - 1) console.log(`${i + 1}/${frames}`);
  }

  await browser.close();

  const made = fs.readdirSync(out).filter(x => /^frame_\d{5}\.png$/.test(x));
  if (made.length === 0) throw new Error(`No frames were written to ${out}`);
  console.log(`Wrote ${made.length} frames`);
})().catch(e => {
  console.error(e.stack || e.message || e);
  process.exit(1);
});
