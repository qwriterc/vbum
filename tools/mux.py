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
    frame_files = sorted(FRAMES.glob('frame_*.png'))
    if not frame_files:
        sys.exit('No rendered frames found in output/frames. Run: node tools/render_frames.js --out output/frames --fps 30')

    first = FRAMES / 'frame_00000.png'
    if not first.exists():
        sys.exit(f'Missing first frame: {first}. Frames must be named frame_00000.png, frame_00001.png, ...')

    mix = OUT / 'mix.wav'
    if not mix.exists():
        sys.exit('Missing output/mix.wav. Run: python tools/mix_audio.py')

    out = OUT / 'final.mp4'
    prefer_nvenc = bool(CFG.get('render', {}).get('prefer_nvenc', True))
    use_nvenc = prefer_nvenc and shutil.which('nvidia-smi') and has_encoder('h264_nvenc')

    if use_nvenc:
        vcodec = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '18', '-profile:v', 'high']
        print('Muxing with h264_nvenc')
    else:
        vcodec = ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(CFG['render']['crf']), '-profile:v', 'high']
        print('Muxing with libx264')

    cmd = [
        'ffmpeg', '-y',
        '-framerate', str(fps),
        '-start_number', '0',
        '-i', str(FRAMES / 'frame_%05d.png'),
        '-i', str(mix),
        *vcodec,
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-shortest',
        str(out),
    ]
    print(f'Muxing {len(frame_files)} frames + {mix}')
    subprocess.check_call(cmd)
    if not out.exists() or out.stat().st_size < 1024:
        sys.exit('ffmpeg finished but output/final.mp4 was not created correctly')
    print('Created', out, f'({out.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
