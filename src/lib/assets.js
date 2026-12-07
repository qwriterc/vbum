(function () {
  const A = (window.ASSETLOADER = {});
  A.load = async function (manifestUrl) {
    let man = { images: [], music: [], sfx: [] };
    try { man = await (await fetch(manifestUrl)).json(); } catch (e) { console.warn('No asset manifest yet; fallbacks will be used.'); }
    const images = {};
    await Promise.all((man.images || []).map(async (a) => {
      try {
        const img = new Image();
        img.crossOrigin = 'anonymous';
        img.src = '../' + a.file;
        await img.decode();
        images[a.id] = img;
      } catch (e) { console.warn('asset missing, using fallback:', a.id); }
    }));
    return { images, manifest: man };
  };
})();
