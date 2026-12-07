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

export function glRenderer(canvas) {
  const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
  if (!gl) return 'no webgl';
  const ext = gl.getExtension('WEBGL_debug_renderer_info');
  return String(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));
}

export async function captureAll({ api, style, config, post, onProgress }) {
  const fps = config.fps;
  const total = Math.round(api.duration * fps);
  const canvas = document.getElementById('frame');
  const renderer = glRenderer(canvas);
  await post('/meta', { total, width: api.width, height: api.height, fps, duration: api.duration, renderer });

  const inflight = Math.max(2, Math.min(8, Math.round(600 / (api.width || 1080))));
  let sent = 0;
  let failed = null;
  const workers = Array.from({ length: inflight }, async () => {
    for (;;) {
      const i = sent;
      if (failed || i >= total) return;
      sent++;
      try {
        api.seek(i / fps);
        const dataUrl = canvas.toDataURL('image/png');
        await post('/frame/' + i, { dataUrl });
        if (onProgress) onProgress(i + 1, total);
      } catch (err) {
        failed = String(err);
        return;
      }
    }
  });
  await Promise.all(workers);
  if (failed) throw new Error('frame upload failed: ' + failed);
  canvas.width = canvas.width; // drop the capture buffer

  if (config.audio !== false && style && typeof style.sound === 'function') {
    const res = await SOUND.renderOffline(style.sound, api.duration, 48000);
    const wav = encodeWav(res.inter, res.sr);
    await post('/audio', wav.blob);
  }
  await post('/done', { total });
}
