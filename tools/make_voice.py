#!/usr/bin/env python3
import json,pathlib,sys,torch,torchaudio
ROOT=pathlib.Path(__file__).resolve().parents[1]; OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
def main():
 cfg=json.loads((ROOT/'config/voice.json').read_text()); beats=json.loads((ROOT/'content/beats.json').read_text())['beats']; ref=cfg.get('reference_wav')
 if ref and not cfg.get('consent'): sys.exit('Voice reference requires consent:true')
 from chatterbox.tts import ChatterboxTTS
 model=ChatterboxTTS.from_pretrained(device='cuda' if torch.cuda.is_available() else 'cpu'); parts=[]; meta=[]; sr=getattr(model,'sr',None) or getattr(model,'sample_rate',None) or 24000
 for i,b in enumerate(beats):
  kw={'exaggeration':cfg.get('exaggeration',.45),'cfg_weight':cfg.get('cfg_weight',.5)}
  if ref: kw['audio_prompt_path']=str(ROOT/ref)
  wav=model.generate(b['narration'],**kw); wav=wav.detach().cpu() if isinstance(wav,torch.Tensor) else torch.tensor(wav); wav=wav.unsqueeze(0) if wav.ndim==1 else wav; p=OUT/f'voice_beat_{i:02d}.wav'; torchaudio.save(str(p),wav,sr); d=wav.shape[-1]/sr; meta.append({'index':i,'beat':b['beat'],'text':b['narration'],'file':str(p.relative_to(ROOT)),'duration':d}); parts += [wav,torch.zeros((wav.shape[0],int(sr*.18)))]
 full=torch.cat(parts,dim=1); torchaudio.save(str(OUT/'voice.wav'),full,sr); (OUT/'voice.json').write_text(json.dumps({'sample_rate':sr,'duration':full.shape[-1]/sr,'beats':meta},indent=2))
if __name__=='__main__': main()
