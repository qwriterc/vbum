#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'


def silence(p, d, sr=48000):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(float(d) * sr))
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b'\0\0\0\0' * frames)


def fnum(x):
    # ffmpeg 6.1 in Ubuntu rejects durations like .9, so always write 0.900.
    return f'{max(0.0, float(x)):.3f}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    timeline_path = ROOT / 'content/timeline.json'
    if not timeline_path.exists():
        sys.exit('Missing content/timeline.json. Run: python tools/build_timeline.py')

    tl = json.loads(timeline_path.read_text())
    dur = float(tl.get('duration', 0))
    if dur <= 0:
        sys.exit(f'Invalid timeline duration: {dur}')

    voice = OUT / 'voice.wav'
    if not voice.exists():
        sys.exit('Missing output/voice.wav. Run: python tools/make_voice.py')

    mp = ROOT / 'content/assets.manifest.json'
    man = json.loads(mp.read_text()) if mp.exists() else {}

    music = None
    if man.get('music'):
        maybe = ROOT / man.get('music', [{}])[0].get('file', '')
        if maybe.exists() and maybe.stat().st_size > 44:
            music = maybe
    if music is None:
        music = OUT / 'silence_music.wav'
        silence(music, dur)

    sfx = OUT / 'silence_sfx.wav'
    silence(sfx, dur)

    out_mix = OUT / 'mix.wav'
    fade_in = min(0.9, max(0.05, dur / 4))
    fade_out = min(1.6, max(0.05, dur / 3))
    fade_out_start = max(0.0, dur - fade_out)

    filt = (
        f'[0:a]highpass=f=85,loudnorm=I=-16:TP=-1.5:LRA=7[vo];'
        f'[1:a]aloop=loop=-1:size=2000000000,'
        f'atrim=0:{fnum(dur)},'
        f'afade=t=in:d={fnum(fade_in)},'
        f'afade=t=out:st={fnum(fade_out_start)}:d={fnum(fade_out)},'
        f'loudnorm=I=-30:TP=-6:LRA=9[mus];'
        f'[2:a]atrim=0:{fnum(dur)},asetpts=PTS-STARTPTS[sfx];'
        f'[vo][mus][sfx]amix=inputs=3:duration=longest:normalize=0,'
        f'alimiter=limit=0.891,loudnorm=I=-14:TP=-1:LRA=9[out]'
    )

    cmd = [
        'ffmpeg', '-y',
        '-i', str(voice),
        '-i', str(music),
        '-i', str(sfx),
        '-filter_complex', filt,
        '-map', '[out]',
        '-ar', '48000',
        '-ac', '2',
        str(out_mix),
    ]
    print('Mixing audio:', {'duration': round(dur, 3), 'voice': str(voice), 'music': str(music), 'sfx': str(sfx)})
    subprocess.check_call(cmd)
    if not out_mix.exists() or out_mix.stat().st_size <= 44:
        sys.exit('ffmpeg finished but output/mix.wav was not created correctly')
    print('Created', out_mix, f'({out_mix.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
