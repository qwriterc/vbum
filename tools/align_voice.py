#!/usr/bin/env python3
import json,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]; OUT=ROOT/'output'
def main():
 p=OUT/'voice.json'
 if not p.exists(): sys.exit('Missing output/voice.json. Run: python tools/make_voice.py')
 meta=json.loads(p.read_text()); words=[]; cursor=0.0
 for b in meta['beats']:
  toks=re.findall(r"[A-Za-z0-9$.'-]+",b['text']); d=max(.1,b['duration'])
  if not toks: cursor+=d+.18; continue
  for i,w in enumerate(toks): words.append({'word':w,'start':round(cursor+d*i/len(toks),4),'end':round(cursor+d*(i+.82)/len(toks),4),'score':0})
  cursor+=d+.18
 (ROOT/'content/words.json').write_text(json.dumps({'engine':'estimated_from_beat_audio','voice_engine':meta.get('engine','unknown'),'words':words},indent=2)); print('aligned',len(words),'words')
if __name__=='__main__': main()
