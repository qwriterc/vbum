#!/usr/bin/env python3
import json,pathlib,subprocess,wave,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]; OUT=ROOT/'output'
def silence(p,d,sr=48000):
 with wave.open(str(p),'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(b'\0\0\0\0'*int(d*sr))
def main():
 tl=json.loads((ROOT/'content/timeline.json').read_text()); dur=tl['duration']; mp=ROOT/'content/assets.manifest.json'; man=json.loads(mp.read_text()) if mp.exists() else {}; music=ROOT/man.get('music',[{}])[0].get('file','') if man.get('music') else OUT/'silence_music.wav'; sfx=OUT/'silence_sfx.wav'
 if not pathlib.Path(music).exists(): music=OUT/'silence_music.wav'; silence(music,dur)
 silence(sfx,dur); voice=OUT/'voice.wav'
 if not voice.exists(): sys.exit('Missing voice.wav')
 filt=f'[0:a]highpass=f=85,loudnorm=I=-16:TP=-1.5:LRA=7[vo];[1:a]aloop=loop=-1:size=2000000000,atrim=0:{dur},afade=t=in:d=.9,afade=t=out:st={max(0,dur-1.6)}:d=1.6,loudnorm=I=-30:TP=-6:LRA=9[mus];[vo][mus][2:a]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=.891,loudnorm=I=-14:TP=-1:LRA=9[out]'
 subprocess.check_call(['ffmpeg','-y','-i',str(voice),'-i',str(music),'-i',str(sfx),'-filter_complex',filt,'-map','[out]','-ar','48000','-ac','2',str(OUT/'mix.wav')])
if __name__=='__main__': main()
