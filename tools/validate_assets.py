#!/usr/bin/env python3
import json,pathlib,hashlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]; cfg=json.loads((ROOT/'config/sources.json').read_text()); mp=ROOT/'content/assets.manifest.json'
def main():
 if not mp.exists(): print('No manifest yet; visual fallbacks permitted for storyboard.'); return
 m=json.loads(mp.read_text()); errors=[]
 for group in ('images','music','sfx'):
  for a in m.get(group,[]):
   for f in cfg['require_fields']:
    if not a.get(f): errors.append(f'{group}/{a.get("id")}: missing {f}')
   lic=(a.get('license') or '').lower()
   if any(x.lower() in lic for x in cfg['blocked_licenses']): errors.append(f'{a.get("id")}: blocked {lic}')
   p=ROOT/a.get('file','')
   if not p.exists(): errors.append(f'{a.get("id")}: missing file')
   elif a.get('sha256') and hashlib.sha256(p.read_bytes()).hexdigest()!=a['sha256']: errors.append(f'{a.get("id")}: hash mismatch')
 for e in errors: print('ERROR',e)
 if errors: sys.exit(1)
 print('Assets validated')
if __name__=='__main__': main()
