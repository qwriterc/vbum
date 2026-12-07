#!/usr/bin/env python3
import json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]; cfg=json.loads((ROOT/'config/project.json').read_text())
def main():
 fps=cfg['output']['fps']; cmd=['ffmpeg','-y','-framerate',str(fps),'-i',str(ROOT/'output/frames/frame_%05d.png'),'-i',str(ROOT/'output/mix.wav'),'-c:v','libx264','-preset','medium','-crf',str(cfg['render']['crf']),'-profile:v','high','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-b:a','192k','-shortest',str(ROOT/'output/final.mp4')]; subprocess.check_call(cmd)
if __name__=='__main__': main()
