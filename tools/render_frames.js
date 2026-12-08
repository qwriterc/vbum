#!/usr/bin/env node
// Fast deterministic renderer. JPEG capture is 3-6x faster than PNG for textured collage frames.
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');
const arg = (n,d) => { const i=process.argv.indexOf('--'+n); return i>=0?process.argv[i+1]:d; };
const flag = (n) => process.argv.includes('--'+n);

(async()=>{
  const root=path.resolve(__dirname,'..');
  const out=path.resolve(root,arg('out','output/frames'));
  const fps=Number(arg('fps','30'));
  const resume=flag('resume');
  const cfg=JSON.parse(fs.readFileSync(path.join(root,'config/project.json'),'utf8'));
  const format=(cfg.render.capture_format||'jpeg').toLowerCase()==='png'?'png':'jpeg';
  const ext=format==='png'?'png':'jpg';
  const quality=Math.max(60,Math.min(100,Number(cfg.render.capture_quality||92)));
  const html=path.join(root,'src/index.html');
  if(!fs.existsSync(html)) throw new Error(`Missing ${html}`);
  fs.mkdirSync(out,{recursive:true});

  let browser=null,lastErr=null;
  for(const mode of ['shell',true]){
    try{
      browser=await puppeteer.launch({headless:mode,protocolTimeout:300000,args:[
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--allow-file-access-from-files','--font-render-hinting=none','--force-color-profile=srgb',
        '--disable-gpu-vsync','--hide-scrollbars'
      ]});
      console.log(`Chrome launched (headless=${mode})`);
      break;
    }catch(e){ lastErr=e; console.warn(`headless=${mode} failed: ${String(e.message||e).split('\n')[0]}`); }
  }
  if(!browser){
    const msg=String((lastErr&&lastErr.message)||lastErr);
    const lib=(msg.match(/shared libraries: (\S+?):/)||[])[1];
    if(lib){
      console.error(`\nChrome cannot start: missing system library ${lib}.`);
      console.error('Fix in Colab:  !bash tools/install_chrome_deps.sh && bash tools/check_chrome.sh\n');
    }
    throw lastErr;
  }

  const page=await browser.newPage();
  page.on('pageerror',e=>console.error('[pageerror]',e.stack||e.message));
  await page.setViewport({width:Number(cfg.output.w),height:Number(cfg.output.h),deviceScaleFactor:1});
  await page.goto('file://'+html+'?mode=render',{waitUntil:'networkidle0',timeout:120000});
  await page.waitForFunction('document.body.dataset.ready === "1"',{timeout:120000});
  const info=await page.evaluate(()=>{const c=document.getElementById('cv');return {duration:Number(window.DURATION||0),seek:typeof window.seek==='function',w:c.width,h:c.height};});
  if(!info.seek||!info.duration) throw new Error('Renderer did not initialise window.seek/DURATION');
  const frames=Math.ceil(info.duration*fps);
  console.log(`Fast render: ${frames} frames, ${info.duration.toFixed(2)}s @ ${fps}fps, canvas ${info.w}x${info.h}, ${format} q${quality}`);
  const t0=Date.now(); let made=0,skipped=0;

  for(let i=0;i<frames;i++){
    const file=path.join(out,`frame_${String(i).padStart(5,'0')}.${ext}`);
    if(resume&&fs.existsSync(file)&&fs.statSync(file).size>800){skipped++;continue;}
    const payload=await page.evaluate(({t,fmt,q})=>{
      window.seek(t);
      const c=document.getElementById('cv');
      return c.toDataURL(fmt==='png'?'image/png':'image/jpeg',q/100);
    },{t:i/fps,fmt:format,q:quality});
    fs.writeFileSync(file,Buffer.from(payload.slice(payload.indexOf(',')+1),'base64'));
    made++;
    if(made%90===0||i===frames-1){
      const sec=(Date.now()-t0)/1000,rate=made/Math.max(sec,.001),eta=(frames-i-1)/Math.max(rate,.001);
      console.log(`${i+1}/${frames}  ${rate.toFixed(2)} fps  ETA ${Math.round(eta)}s`);
    }
  }
  await browser.close();

  for(const f of fs.readdirSync(out)){
    const m=f.match(/^frame_(\d{5})\.(png|jpg)$/);
    if(m&&(Number(m[1])>=frames||m[2]!==ext)) fs.unlinkSync(path.join(out,f));
  }
  const count=fs.readdirSync(out).filter(f=>new RegExp(`^frame_\\d{5}\\.${ext}$`).test(f)).length;
  if(count!==frames) throw new Error(`Expected ${frames} ${ext} frames, found ${count}`);
  console.log(`Done: ${count} frames (${skipped} reused) in ${((Date.now()-t0)/60000).toFixed(1)} min`);
})().catch(e=>{console.error(e.stack||e);process.exit(1);});
