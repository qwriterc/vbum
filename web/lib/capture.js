// capture.js: drive the kit frame by frame and hand each PNG to the render server.
// Nothing here knows about ffmpeg or Chromium; tools/render.py does that half.

export function encodeWav(inter, sampleRate) {
  const frames = Math.floor(inter.length / 2);
  const bytes = 44 + frames * 4;
  const buf = new ArrayBuffer(bytes);
  const view = new DataView(buf);
  const ascii = (o, s) => { for (let i = 0; i < s.length; i++) view.setUint8(o + i, s.charCodeAt(i)); };
  ascii(0, 'RIFF');
  view.setUint32(4, bytes - 8, true);
  ascii(8, 'WAVE');
  ascii(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 2, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 4, true);
  view.setUint16(32, 4, true);
  view.setUint16(34, 16, true);
  ascii(36, 'data');
  view.setUint32(40, frames * 4, true);
  let peak = 0;
  for (let i = 0; i < frames * 2; i++) peak = Math.max(peak, Math.abs(inter[i]));
  const gain = peak > 0.98 ? 0.98 / peak : 1;
  for (let i = 0; i < frames * 2; i++) {
    const v = Math.max(-1, Math.min(1, inter[i] * gain));
    view.setInt16(44 + i * 2, v < 0 ? v * 0x8000 : v * 0x7fff, true);
  }
  return { blob: new Blob([buf], { type: 'audio/wav' }), peak, gain };
}

export async function captureAll({ api, style, config, post, onProgress }) {
  const fps = config.fps;
  const total = Math.round(api.duration * fps);
  await post('/meta', { total, width: api.width, height: api.height, fps, duration: api.duration });

  const canvas = document.getElementById('frame');
  for (let i = 0; i < total; i++) {
    const ms = api.seek(i / fps);
    const dataUrl = canvas.toDataURL('image/png');
    await post('/frame/' + i, { dataUrl, ms });
    if (onProgress) onProgress(i + 1, total);
    if (i % 10 === 0) await new Promise((r) => setTimeout(r, 0));
  }

  if (config.audio !== false && style && typeof style.sound === 'function') {
    const res = await SOUND.renderOffline(style.sound, api.duration, 48000);
    const wav = encodeWav(res.inter, res.sr);
    await post('/audio', wav.blob);
  }
  await post('/done', { total });
}
