#!/usr/bin/env python3
import json,pathlib,sys,subprocess,tempfile
import numpy as np
import soundfile as sf

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
OUT.mkdir(exist_ok=True)

def write_audio(path,wav,sr):
 wav=np.asarray(wav,dtype=np.float32).squeeze()
 if wav.ndim!=1: wav=wav.reshape(-1)
 peak=float(np.max(np.abs(wav))) if wav.size else 0
 if peak>1: wav=wav/peak*.95
 sf.write(str(path),wav,sr,subtype='PCM_16')
 return wav

def espeak_beat(text,path,sr=24000):
 with tempfile.TemporaryDirectory() as td:
  raw=pathlib.Path(td)/'raw.wav'
  subprocess.check_call(['espeak-ng','-v','en-us','-s','150','-w',str(raw),text],stdout=subprocess.DEVNULL)
  subprocess.check_call(['ffmpeg','-loglevel','error','-y','-i',str(raw),'-ar',str(sr),'-ac','1',str(path)])
 wav,_=sf.read(str(path),dtype='float32')
 return np.asarray(wav,dtype=np.float32),sr

def main():
 cfg=json.loads((ROOT/'config/voice.json').read_text())
 beats=json.loads((ROOT/'content/beats.json').read_text())['beats']
 ref=cfg.get('reference_wav')
 if ref and not cfg.get('consent'): sys.exit('Voice reference requires consent:true')
 model=None; engine='Chatterbox'; sr=24000; load_error=None
 try:
  import torch
  from chatterbox.tts import ChatterboxTTS
  device='cuda' if torch.cuda.is_available() else 'cpu'
  model=ChatterboxTTS.from_pretrained(device=device)
  sr=int(getattr(model,'sr',None) or getattr(model,'sample_rate',None) or 24000)
  print(f'Voice engine: Chatterbox on {device}, {sr} Hz')
 except Exception as e:
  load_error=f'{type(e).__name__}: {e}'
  engine='espeak-ng fallback'
  print('WARNING: Chatterbox could not start; using espeak-ng fallback.')
  print(load_error)

 parts=[]; meta=[]; gap=np.zeros(int(sr*.18),dtype=np.float32)
 for i,b in enumerate(beats):
  p=OUT/f'voice_beat_{i:02d}.wav'
  if model is not None:
   kw={'exaggeration':cfg.get('exaggeration',.45),'cfg_weight':cfg.get('cfg_weight',.5)}
   if ref: kw['audio_prompt_path']=str(ROOT/ref)
   try:
    wav=model.generate(b['narration'],**kw)
    if hasattr(wav,'detach'): wav=wav.detach().cpu().numpy()
    wav=write_audio(p,wav,sr)
   except Exception as e:
    print(f'WARNING: Chatterbox failed on beat {i}; using espeak-ng for this beat: {e}')
    wav,_=espeak_beat(b['narration'],p,sr)
    engine='Chatterbox + espeak-ng fallback'
  else:
   wav,_=espeak_beat(b['narration'],p,sr)
  d=len(wav)/sr
  meta.append({'index':i,'beat':b['beat'],'text':b['narration'],'file':str(p.relative_to(ROOT)),'duration':d})
  parts.extend([wav,gap])
 full=np.concatenate(parts) if parts else np.zeros(sr,dtype=np.float32)
 write_audio(OUT/'voice.wav',full,sr)
 payload={'engine':engine,'sample_rate':sr,'duration':len(full)/sr,'beats':meta}
 if load_error: payload['chatterbox_error']=load_error
 (OUT/'voice.json').write_text(json.dumps(payload,indent=2))
 print(f'Created voice.wav: {payload["duration"]:.2f}s using {engine}')

if __name__=='__main__': main()
