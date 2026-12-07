(function () {
  const params = new URLSearchParams(location.search), RENDER = params.get('mode') === 'render';
  if (RENDER) document.body.classList.add('render');
  const cv = document.getElementById('cv'), ctx = cv.getContext('2d', { willReadFrequently: true });
  let PROJ, TL, ASSETS, audio = null, playing = false, loop = true, sound = true, t = 0, raf = 0, last = 0;
  async function fetchJson(url, fallback) { try { return await (await fetch(url)).json(); } catch (e) { return fallback; } }
  async function boot() {
    PROJ = await fetchJson('../config/project.json', { logical:{w:1280,h:720}, render:{device_scale:1.5}, output:{fps:30}, style:{} }); window.PROJECT = PROJ;
    const scale = PROJ.render.device_scale; cv.width = PROJ.logical.w * scale; cv.height = PROJ.logical.h * scale; if (!RENDER) fitToWindow();
    await Promise.all([document.fonts.load('400 108px "Anton"', 'AaZz09$.,'), document.fonts.load('700 30px "Oswald"', 'AaZz09$.,'), document.fonts.load('400 30px "Oswald"', 'AaZz09$.,')]); await document.fonts.ready;
    TL = await fetchJson('../content/timeline.json', demoTimeline(PROJ)); TL.camera = makeCamera(TL); TL.whipAt = makeWhip(TL);
    ASSETS = await ASSETLOADER.load('../content/assets.manifest.json'); initExplainer(TL, ASSETS);
    if (!RENDER) { audio = new Audio('../output/mix.wav'); audio.preload = 'auto'; document.getElementById('scrub').max = Math.round(TL.duration * 1000); wireUI(); }
    window.seek(0); document.body.dataset.ready = '1';
  }
  function demoTimeline() { return { title:'Demo', header:'ARCHIVAL COLLAGE EXPLAINER', duration:12, beats:[{index:0,id:'demo',move:'scene',in:0,out:12,narration:'Demo',photos:[{id:'demo_photo',at:.3,x:650,y:390,from:[420,500],w:620,h:410,rot:-.03,tape:[[-200,-190,-.08],[200,-190,.08]]}],headline:{text:'A STEEL BOX',x:360,y:160,rot:-.02,at:.6,invert:true,torn:[0,1,0,1]},highlight:'STEEL BOX',highlight_at:1.1,highlight_dur:.7,sublabel:{text:'DEMO FALLBACK FRAME',x:96,y:626,at:1.2},arrows:[{at:1.6,dur:.8,a:[240,500],c:[430,420],b:[710,410]}],ring:null,cam:{x:0,y:0,z:1}}] }; }
  function fitToWindow(){ const pad=24, availW=innerWidth-pad*2, availH=innerHeight-58-pad*2, s=Math.min(availW/cv.width, availH/cv.height); cv.style.width=cv.width*s+'px'; cv.style.height=cv.height*s+'px'; }
  addEventListener('resize', () => { if (!RENDER) fitToWindow(); });
  function makeCamera(tl){ const keys=tl.beats.map((b)=>({t:b.in,...(b.cam||{x:0,y:0,z:1})})); return (time)=>{ let i=0; while(i<keys.length-1&&time>=keys[i+1].t)i++; const a=keys[i], b=keys[Math.min(i+1,keys.length-1)], span=Math.max(.0001,b.t-a.t), u=H.ease.inOut(H.clamp((time-a.t)/span)); return {x:H.lerp(a.x,b.x,u),y:H.lerp(a.y,b.y,u),z:H.lerp(a.z,b.z,u)}; }; }
  function makeWhip(tl){ const whips=tl.beats.filter((b)=>b.move==='scene'&&b.index>0).map((b)=>({at:b.in-.13,dur:.26,dir:b.index%2?1:-1})); return (time)=>{ for(const w of whips){ if(time>=w.at&&time<=w.at+w.dur)return {prog:(time-w.at)/w.dur,dir:w.dir}; } return null; }; }
  window.seek=function(time){ t=Math.max(0,Math.min(TL.duration,time)); const s=PROJ.render.device_scale; ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=1; ctx.globalCompositeOperation='source-over'; ctx.filter='none'; ctx.clearRect(0,0,cv.width,cv.height); ctx.save(); ctx.scale(s,s); explainer(ctx,PROJ.logical.w,PROJ.logical.h,t); ctx.restore(); if(!RENDER){ document.getElementById('scrub').value=Math.round(t*1000); document.getElementById('time').textContent=t.toFixed(2)+' / '+TL.duration.toFixed(2); } };
  function tick(now){ if(!playing)return; const dt=(now-last)/1000; last=now; let nt=t+dt; if(nt>=TL.duration){ if(loop){ nt=0; if(audio&&sound){ audio.currentTime=0; audio.play().catch(()=>{}); } } else { nt=TL.duration; pause(); } } window.seek(nt); raf=requestAnimationFrame(tick); }
  function play(){ if(playing)return; playing=true; last=performance.now(); if(audio&&sound){ audio.currentTime=t; audio.play().catch(()=>{}); } document.getElementById('play').textContent='PAUSE'; raf=requestAnimationFrame(tick); }
  function pause(){ playing=false; cancelAnimationFrame(raf); if(audio)audio.pause(); document.getElementById('play').textContent='PLAY'; }
  function wireUI(){ document.getElementById('play').onclick=()=>playing?pause():play(); document.getElementById('scrub').oninput=(e)=>{ const was=playing; pause(); window.seek(Number(e.target.value)/1000); if(was)play(); }; document.getElementById('sound').onclick=(e)=>{ sound=!sound; e.target.textContent=sound?'SOUND ON':'SOUND OFF'; if(!sound&&audio)audio.pause(); else if(sound&&playing&&audio){ audio.currentTime=t; audio.play().catch(()=>{}); } }; document.getElementById('loop').onclick=(e)=>{ loop=!loop; e.target.textContent=loop?'LOOP ON':'LOOP OFF'; }; }
  boot();
})();
