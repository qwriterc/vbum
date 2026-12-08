#!/usr/bin/env python3
"""Final mix: Chatterbox VO (front) + licensed music bed (ducked) + licensed SFX bus."""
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
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b'\0\0\0\0' * max(1, int(float(d) * sr)))


def fnum(x):
    # ffmpeg 6.1 rejects durations like .9; always write 0.900
    return f'{max(0.0, float(x)):.3f}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tlp = ROOT / 'content/timeline.json'
    if not tlp.exists():
        sys.exit('Missing content/timeline.json. Run: python tools/build_timeline.py')
    dur = float(json.loads(tlp.read_text()).get('duration', 0))
    if dur <= 0:
        sys.exit(f'Invalid timeline duration: {dur}')
    voice = OUT / 'voice.wav'
    if not voice.exists():
        sys.exit('Missing output/voice.wav. Run: python tools/make_voice.py')

    mp = ROOT / 'content/assets.manifest.json'
    man = json.loads(mp.read_text()) if mp.exists() else {}
    music = None
    if man.get('music'):
        maybe = ROOT / man['music'][0].get('file', '')
        if maybe.exists() and maybe.stat().st_size > 44:
            music = maybe
    if music is None:
        music = OUT / 'silence_music.wav'
        silence(music, dur)
        print('No licensed music in manifest: running voice-only bed (silence).')

    sfx = OUT / 'sfx_bus.wav'
    if not sfx.exists():
        sfx = OUT / 'silence_sfx.wav'
        silence(sfx, dur)

    lead = 0.7
    fade_in = min(0.9, max(0.05, dur / 4))
    fade_out = min(1.6, max(0.05, dur / 3))

    # Voice: resample to 48k, pre-gain -6 dB so the high-pass never clips, delay by the lead-in,
    # pad to full length, then normalise. Music: loop, trim, fade, sit at -30 LUFS, sidechain-duck under VO.
    lead_ms = int(lead * 1000)
    filt = (
        f'[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=-6dB,highpass=f=85,'
        f'adelay={lead_ms}|{lead_ms},apad,atrim=0:{fnum(dur)},'
        f'loudnorm=I=-16:TP=-1.5:LRA=7[vo];'
        f'[vo]asplit=2[vo_main][vo_key];'
        f'[1:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2000000000,'
        f'atrim=0:{fnum(dur)},afade=t=in:d={fnum(fade_in)},'
        f'afade=t=out:st={fnum(dur - fade_out)}:d={fnum(fade_out)},'
        f'loudnorm=I=-30:TP=-6:LRA=9[mus];'
        f'[mus][vo_key]sidechaincompress=threshold=0.05:ratio=6:attack=120:release=520[mus_d];'
        f'[2:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{fnum(dur)}[sfx];'
        f'[vo_main][mus_d][sfx]amix=inputs=3:duration=first:normalize=0,'
        f'alimiter=limit=0.891,loudnorm=I=-14:TP=-1:LRA=9[out]'
    )
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
           '-i', str(voice), '-i', str(music), '-i', str(sfx),
           '-filter_complex', filt, '-map', '[out]', '-ar', '48000', '-ac', '2', str(OUT / 'mix.wav')]
    print('Mixing audio:', {'duration': round(dur, 3), 'voice': voice.name, 'music': music.name, 'sfx': sfx.name})
    subprocess.check_call(cmd)
    mix = OUT / 'mix.wav'
    if not mix.exists() or mix.stat().st_size <= 44:
        sys.exit('ffmpeg finished but output/mix.wav was not created correctly')
    print('Created', mix, f'({mix.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
