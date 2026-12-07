#!/usr/bin/env python3
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]; OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
def main():
 mp=ROOT/'content/assets.manifest.json'; man=json.loads(mp.read_text()) if mp.exists() else {}; lines=['CREDITS AND LICENCES','']
 for g in ('images','music','sfx'):
  lines += [g.upper()]
  for a in man.get(g,[]): lines += [f"{a.get('id')} | {a.get('author')} | {a.get('license')}",f"Source: {a.get('source_page')}",f"SHA-256: {a.get('sha256')}",'']
 (OUT/'credits.txt').write_text('\n'.join(lines)); (OUT/'assets.used.json').write_text(json.dumps(man,indent=2))
if __name__=='__main__': main()
