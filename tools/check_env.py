#!/usr/bin/env python3
import shutil,subprocess,json,os,sys
def main():
 info={}; errors=[]
 try: g=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],text=True).strip()
 except: g=''
 info['gpu']=g or 'none'; required=os.getenv('REQUIRED_GPU','T4')
 if not g: errors.append('No NVIDIA GPU')
 elif required!='any' and required.lower() not in g.lower(): errors.append(f'Requires {required}; found {g}')
 for x in ('ffmpeg','ffprobe','node'):
  info[x]=shutil.which(x) or 'missing'
  if not shutil.which(x): errors.append('Missing '+x)
 print(json.dumps(info,indent=2))
 if errors: print('\n'.join(errors)); sys.exit(1)
if __name__=='__main__': main()
