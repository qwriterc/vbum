#!/usr/bin/env python3
import json,hashlib,pathlib,requests,urllib.parse,argparse,time
ROOT=pathlib.Path(__file__).resolve().parents[1]; CACHE=ROOT/'assets/cache'; UA={'User-Agent':'vbum-editorial-explainer/1.0'}
def loc(q,n=8):
 u=f'https://www.loc.gov/photos/?q={urllib.parse.quote(q)}&fo=json&c={n}'; data=requests.get(u,headers=UA,timeout=30).json(); out=[]
 for x in data.get('results',[]):
  urls=x.get('image_url') or []; rights=str(x.get('rights') or x.get('rights_advisory') or '')
  if urls and ('no known restrictions' in rights.lower() or 'public domain' in rights.lower()): out.append({'download_url':urls[-1] if urls[-1].startswith('http') else 'https:'+urls[-1],'source_name':'Library of Congress','source_page':x.get('id',''),'license':'Public Domain','author':(x.get('contributor') or ['Unknown'])[0],'credit_line':'Library of Congress','title':x.get('title','')})
 return out
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true'); a=ap.parse_args(); reqs=json.loads((ROOT/'content/asset_requests.json').read_text())['requests']; mp=ROOT/'content/assets.manifest.json'; man=json.loads(mp.read_text()) if mp.exists() else {'images':[],'music':[],'sfx':[]}; have={x['id'] for x in man['images']}
 for r in reqs:
  if r['id'] in have: continue
  try: cand=loc(r['query'])
  except Exception as e: print('source error',e); continue
  if not cand: print('NO MATCH',r['id']); continue
  x=cand[0]; print(r['id'],x['source_page'])
  if a.dry_run: continue
  raw=requests.get(x['download_url'],headers=UA,timeout=90).content; CACHE.mkdir(parents=True,exist_ok=True); p=CACHE/(r['id']+'.jpg'); p.write_bytes(raw); x.update({'id':r['id'],'file':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'treatment':{'cell':4,'con':1.26,'lift':.02,'border':13,'torn':[0,1,1,0]}}); man['images'].append(x); mp.write_text(json.dumps(man,indent=2)); time.sleep(.5)
if __name__=='__main__': main()
