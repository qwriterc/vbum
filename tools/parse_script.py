#!/usr/bin/env python3
import re,json,pathlib,yaml
ROOT=pathlib.Path(__file__).resolve().parents[1]
def parse(text):
 blocks=[b.strip() for b in re.split(r'^---\s*$',text,flags=re.M) if b.strip()]; out=[]; i=0
 while i<len(blocks):
  if not re.match(r'^\s*beat\s*:',blocks[i]): i+=1; continue
  m=yaml.safe_load(blocks[i]) or {}; m['narration']=' '.join((blocks[i+1] if i+1<len(blocks) else '').split()); m['index']=len(out); m.setdefault('move','continuous'); m.setdefault('assets',[]); m.setdefault('sfx',[]); out.append(m); i+=2
 return out
def main():
 beats=parse((ROOT/'content/script.md').read_text()); words=sum(len(b['narration'].split()) for b in beats)
 (ROOT/'content/beats.json').write_text(json.dumps({'beats':beats,'word_count':words,'estimated_vo_s':round(words/150*60,2)},indent=2))
 seen={}
 for b in beats:
  for aid in b['assets']:
   if aid in seen: seen[aid]['beats'].append(b['beat']); continue
   q=re.sub(r'[_\d]+',' ',aid).strip(); seen[aid]={'id':aid,'beats':[b['beat']],'role':'archival photo','query':q+' archival photograph','orientation':'landscape','min_px':1100,'license_required':['Public Domain','CC0','CC BY'],'fallback':'paper silhouette: '+q}
 (ROOT/'content/asset_requests.json').write_text(json.dumps({'requests':list(seen.values())},indent=2)); print(f'{len(beats)} beats, {words} words')
if __name__=='__main__': main()
