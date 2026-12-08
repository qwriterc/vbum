(function () {
  const params = new URLSearchParams(location.search), RENDER = params.get('mode') === 'render';
  if (RENDER) document.body.classList.add('render');
  const cv = document.getElementById('cv'), ctx = cv.getContext('2d', { willReadFrequently: true });
  let PROJ, TL, ASSETS, audio = null, playing = false, loop = true, sound = true, t = 0, raf = 0, last = 0;

  async function fetchJson(url, fb) { try { return await (await fetch(url)).json(); } catch { return fb; } }

  async function boot() {
    PROJ = await fetchJson('../config/project.json', {
      logical:{w:1280,h:720}, output:{w:1600,h:900,fps:30},
      render:{device_scale:1.25,capture_format:'jpeg'}, style:{}, timing:{}
    });
    window.PROJECT = PROJ;
    const lw = PROJ.logical.w, lh = PROJ.logical.h;
    const ow = PROJ.output.w, oh = PROJ.output.h;
    cv.width = ow; cv.height = oh;
    if (!RENDER) fitToWindow();

    await Promise.all([
      document.fonts.load('400 108px "Anton"', 'AaZz0$'),
      document.fonts.load('400 48px "Anton"', 'AaZz0$'),
      document.fonts.load('700 30px "Oswald"', 'AaZz0$'),
      document.fonts.load('400 30px "Oswald"', 'AaZz0$'),
      document.fonts.load('400 22px "Oswald"', 'AaZz0$'),
    ]);
    await document.fonts.ready;

    TL = await fetchJson('../content/timeline.json', demoTimeline());
    TL.camera = makeCamera(TL);
    TL.transitionAt = makeTransitions(TL);
    TL.whipAt = TL.transitionAt; // backwards compatible name

    ASSETS = await ASSETLOADER.load('../content/assets.manifest.json');
    initExplainer(TL, ASSETS);

    if (!RENDER) {
      audio = new Audio('../output/mix.wav'); audio.preload = 'auto';
      document.getElementById('scrub').max = Math.round(TL.duration * 1000);
      wireUI();
    }
    window.seek(0);
    document.body.dataset.ready = '1';
  }

  function demoTimeline() {
    return {
      title:'Demo', header:'ARCHIVAL COLLAGE EXPLAINER', duration:12,
      beats:[{index:0,id:'hook',move:'scene',entry:'drop',in:0,out:12,
        narration:'Demo', number:false,
        photos:[{id:'demo_photo',at:.25,x:660,y:390,from:[440,620],w:640,h:420,rot:-.03,move:'drop',
          tape:[[-210,-196,-.08],[210,-196,.08]]}],
        headline:{text:'A STEEL BOX',x:340,y:155,rot:-.018,at:.5,invert:true,torn:[0,1,0,1]},
        highlight:'STEEL BOX',highlight_at:.9,highlight_dur:.6,
        sublabel:null, arrows:[], ring:null,
        cam:{x:0,y:0,z:1}, sfx:[]
      }]
    };
  }

  function fitToWindow() {
    const pad=24, s=Math.min((innerWidth-pad*2)/cv.width,(innerHeight-62-pad*2)/cv.height);
    cv.style.width=cv.width*s+'px'; cv.style.height=cv.height*s+'px';
  }
  addEventListener('resize', ()=>{ if(!RENDER) fitToWindow(); });

  function makeCamera(tl) {
    const keys = tl.beats.map(b=>({t:b.in,...(b.cam||{x:0,y:0,z:1})}));
    return (time)=>{
      if (!keys.length) return {x:0,y:0,z:1};
      let i=0; while(i<keys.length-1&&time>=keys[i+1].t) i++;
      const a=keys[i], b=keys[Math.min(i+1,keys.length-1)];
      const span=Math.max(.001,b.t-a.t), u=H.ease.inOut(H.clamp((time-a.t)/span));
      return {x:H.lerp(a.x,b.x,u),y:H.lerp(a.y,b.y,u),z:H.lerp(a.z,b.z,u)};
    };
  }

  // Scene changes now rotate through the MOTION transition set instead of one whip.
  function makeTransitions(tl) {
    const names = (window.MOTION && MOTION.TRANSITION_ROTATION) || ['whip'];
    const list = tl.beats
      .filter(b => b.move === 'scene' && b.index > 0)
      .map((b, k) => {
        const name = b.transition || names[k % names.length];
        const dur = name === 'whip' ? .28 : name === 'flash' ? .22 : .42;
        return { at: b.in - dur * .55, dur, name, dir: k % 2 ? 1 : -1, seed: 7 + b.index * 3 };
      });
    return (time) => {
      for (const w of list) {
        if (time >= w.at && time <= w.at + w.dur) {
          return { prog: (time - w.at) / w.dur, dir: w.dir, name: w.name, seed: w.seed };
        }
      }
      return null;
    };
  }

  window.seek = function(time) {
    t = Math.max(0, Math.min(TL.duration, time));
    const lw=PROJ.logical.w;
    const ow=cv.width, oh=cv.height, scale=ow/lw;
    ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=1;
    ctx.globalCompositeOperation='source-over'; ctx.filter='none';
    ctx.clearRect(0,0,ow,oh);
    ctx.save(); ctx.scale(scale,scale);
    explainer(ctx,lw,PROJ.logical.h,t);
    ctx.restore();
    if (!RENDER) {
      document.getElementById('scrub').value=Math.round(t*1000);
      document.getElementById('time').textContent=t.toFixed(2)+' / '+TL.duration.toFixed(2);
    }
  };

  function tick(now) {
    if (!playing) return;
    const dt=(now-last)/1000; last=now;
    let nt=t+dt;
    if (nt>=TL.duration) {
      if (loop) { nt=0; if(audio&&sound){audio.currentTime=0;audio.play().catch(()=>{});} }
      else { nt=TL.duration; pause(); }
    }
    window.seek(nt); raf=requestAnimationFrame(tick);
  }
  function play() {
    if(playing)return; playing=true; last=performance.now();
    if(audio&&sound){audio.currentTime=t;audio.play().catch(()=>{});}
    document.getElementById('play').textContent='PAUSE'; raf=requestAnimationFrame(tick);
  }
  function pause() {
    playing=false; cancelAnimationFrame(raf); if(audio)audio.pause();
    document.getElementById('play').textContent='PLAY';
  }
  function wireUI() {
    document.getElementById('play').onclick=()=>playing?pause():play();
    document.getElementById('scrub').oninput=(e)=>{const was=playing;pause();window.seek(Number(e.target.value)/1000);if(was)play();};
    document.getElementById('sound').onclick=(e)=>{sound=!sound;e.target.textContent=sound?'SOUND ON':'SOUND OFF';if(!sound&&audio)audio.pause();else if(sound&&playing&&audio){audio.currentTime=t;audio.play().catch(()=>{});}};
    document.getElementById('loop').onclick=(e)=>{loop=!loop;e.target.textContent=loop?'LOOP ON':'LOOP OFF';};
    addEventListener('keydown',(e)=>{
      if(e.code==='Space'){e.preventDefault();playing?pause():play();}
      if(e.code==='ArrowRight') window.seek(t+1/30);
      if(e.code==='ArrowLeft') window.seek(t-1/30);
    });
  }
  boot();
})();
