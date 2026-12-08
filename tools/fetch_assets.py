#!/usr/bin/env python3
import json,hashlib,pathlib,requests,urllib.parse,argparse,time,re
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT=pathlib.Path(__file__).resolve().parents[1]; CACHE=ROOT/'assets/cache'
UA={'User-Agent':'vbum-editorial-explainer/1.1 (educational renderer)'}
S=requests.Session(); S.headers.update(UA); S.mount('https://',HTTPAdapter(max_retries=Retry(total=3,backoff_factor=1,status_forcelist=[429,500,502,503,504])))

def clean_query(q):
 return re.sub(r'\s+archival photograph\s*$','',q,flags=re.I).strip()

def loc(q,n=12):
 u=f'https://www.loc.gov/photos/?q={urllib.parse.quote(q)}&fo=json&c={n}'
 data=S.get(u,timeout=(10,60)).json(); out=[]
 for x in data.get('results',[]):
  urls=x.get('image_url') or []; rights=' '.join(map(str,[x.get('rights') or '',x.get('rights_advisory') or '']))
  if urls and ('no known restrictions' in rights.lower() or 'public domain' in rights.lower()):
   url=next((z for z in reversed(urls) if isinstance(z,str) and z.startswith('http')),None)
   if url: out.append({'download_url':url,'source_name':'Library of Congress','source_page':x.get('id',''),'license':'Public Domain','author':(x.get('contributor') or ['Unknown'])[0],'credit_line':'Library of Congress','title':x.get('title','')})
 return out

def commons(q,n=12):
 params={'action':'query','generator':'search','gsrsearch':f'{q} filetype:bitmap','gsrnamespace':6,'gsrlimit':n,'prop':'imageinfo','iiprop':'url|size|extmetadata','iiurlwidth':1800,'format':'json','formatversion':2,'origin':'*'}
 data=S.get('https://commons.wikimedia.org/w/api.php',params=params,timeout=(10,60)).json(); out=[]
 for x in data.get('query',{}).get('pages',[]):
  ii=(x.get('imageinfo') or [{}])[0]; md=ii.get('extmetadata') or {}; lic=(md.get('LicenseShortName') or {}).get('value','')
  allowed=lic=='Public domain' or lic=='CC0' or lic.startswith('CC BY') and 'NC' not in lic and 'ND' not in lic and 'SA' not in lic
  url=ii.get('thumburl') or ii.get('url')
  if allowed and url:
   out.append({'download_url':url,'source_name':'Wikimedia Commons','source_page':ii.get('descriptionurl') or f'https://commons.wikimedia.org/wiki/{urllib.parse.quote(x.get("title",""))}','license':'Public Domain' if lic=='Public domain' else lic,'author':re.sub('<[^>]+>','',(md.get('Artist') or {}).get('value','Unknown'))[:300],'credit_line':'Wikimedia Commons','title':x.get('title','')})
 return out

def candidates(q):
 base=clean_query(q); errors=[]
 for fn,query in ((loc,base),(commons,base),(commons,base+' historical')):
  try:
   found=fn(query)
   if found: return found
  except Exception as e: errors.append(f'{fn.__name__}: {type(e).__name__}: {e}')
 if errors: print('  source warnings:', ' | '.join(errors))
 return []

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true'); a=ap.parse_args()
 reqs=json.loads((ROOT/'content/asset_requests.json').read_text())['requests']; mp=ROOT/'content/assets.manifest.json'
 man=json.loads(mp.read_text()) if mp.exists() else {'images':[],'music':[],'sfx':[]}; have={x['id'] for x in man['images']}
 for r in reqs:
  if r['id'] in have: continue
  cand=candidates(r['query'])
  if not cand: print('NO MATCH',r['id'],'- fallback drawing will be used'); continue
  x=cand[0]; print('FOUND',r['id'],x['source_name'],x['source_page'])
  if a.dry_run: continue
  try:
   resp=S.get(x['download_url'],timeout=(10,120)); resp.raise_for_status(); raw=resp.content
   if len(raw)<10000: raise ValueError('downloaded image is too small')
  except Exception as e: print('DOWNLOAD FAILED',r['id'],e); continue
  CACHE.mkdir(parents=True,exist_ok=True); ext='.png' if 'png' in resp.headers.get('content-type','') else '.jpg'; p=CACHE/(r['id']+ext); p.write_bytes(raw)
  x.update({'id':r['id'],'file':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'treatment':{'cell':4,'con':1.26,'lift':.02,'border':13,'torn':[0,1,1,0]}}); man['images'].append(x); mp.write_text(json.dumps(man,indent=2)); time.sleep(.3)
 print(f'Asset manifest: {len(man["images"])} image(s); missing assets use deterministic paper silhouettes.')
if __name__=='__main__': main()
