// render-frame.js: build one finished frame of a style at a time you choose.
// No capture loop here: it exposes a promise the page or a headless driver can await.

export async function boot(canvas, config) {
  const ratio = config.pixelRatio || 1;
  const stage = await K.run(canvas, window.STYLES[0], {
    samples: config.samples,
    width: Math.round(config.width * ratio),
    height: Math.round(config.height * ratio),
  });
  const api = {
    stage,
    width: stage.W,
    height: stage.H,
    samples: stage.samples,
    duration: stage.duration,
    fps: config.fps,
    frameCount: Math.round(stage.duration * config.fps),
    seek(t) {
      const t0 = performance.now();
      stage.seek(t);
      return performance.now() - t0;
    },
  };
  return api;
}
