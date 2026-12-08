#!/usr/bin/env python3
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/project.json').read_text())
OUT = ROOT / 'output'
FRAMES = OUT / 'frames'


def has_encoder(name):
    try:
        p = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], text=True, capture_output=True, check=True)
        return name in p.stdout
    except Exception:
        return False


def main():
    fps = int(CFG['output']['fps'])
    jpg = sorted(FRAMES.glob('frame_*.jpg'))
    png = sorted(FRAMES.glob('frame_*.png'))
    if jpg:
        ext, pattern = 'jpg', 'frame_%05d.jpg'
    elif png:
        ext, pattern = 'png', 'frame_%05d.png'
    else:
        sys.exit('No rendered frames in output/frames. Run: node tools/render_frames.js --fps 30')
    count = len(jpg or png)

    if not (FRAMES / f'frame_00000.{ext}').exists():
        sys.exit(f'Frames must start at frame_00000.{ext}')

    mix = OUT / 'mix.wav'
    if not mix.exists():
        sys.exit('Missing output/mix.wav. Run: python tools/mix_audio.py')

    out = OUT / 'final.mp4'
    use_nvenc = bool(CFG.get('render', {}).get('prefer_nvenc', True)) and shutil.which('nvidia-smi') and has_encoder('h264_nvenc')
    if use_nvenc:
        vcodec = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '19', '-profile:v', 'high']
        print('Muxing with h264_nvenc')
    else:
        vcodec = ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(CFG['render']['crf']), '-profile:v', 'high']
        print('Muxing with libx264')

    cmd = ['ffmpeg', '-y', '-framerate', str(fps), '-start_number', '0',
           '-i', str(FRAMES / pattern), '-i', str(mix), *vcodec,
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', str(out)]
    print(f'Muxing {count} {ext} frames + {mix.name}')
    subprocess.check_call(cmd)
    if not out.exists() or out.stat().st_size < 1024:
        sys.exit('ffmpeg finished but output/final.mp4 was not created correctly')
    print('Created', out, f'({out.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
