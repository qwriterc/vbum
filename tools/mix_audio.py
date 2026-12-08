#!/usr/bin/env python3
"""Final mix: narration in front, licensed bed ducked, no dead-air ending."""
import json
import pathlib
import subprocess
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'


def silence(p, d, sr=48000):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b'\0\0\0\0' * max(1, int(float(d) * sr)))


def fnum(x): return f'{max(0.0, float(x)):.3f}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tlp = ROOT / 'content/timeline.json'
    if not tlp.exists(): sys.exit('Missing content/timeline.json')
    dur = float(json.loads(tlp.read_text()).get('duration', 0))
    if dur <= 0: sys.exit(f'Invalid timeline duration: {dur}')
    voice = OUT / 'voice.wav'
    if not voice.exists(): sys.exit('Missing output/voice.wav')

    cfg = json.loads((ROOT / 'config/project.json').read_text())
    lead = float(cfg.get('timing', {}).get('lead_in_s', .35))
    tail = float(cfg.get('timing', {}).get('tail_out_s', .6))
    manp = ROOT / 'content/assets.manifest.json'
    man = json.loads(manp.read_text()) if manp.exists() else {}

    music = None
    if man.get('music'):
        candidate = ROOT / man['music'][0].get('file', '')
        if candidate.exists() and candidate.stat().st_size > 44: music = candidate
    if music is None:
        music = OUT / 'silence_music.wav'; silence(music, dur)
        print('No licensed music: narration + SFX only. Add a licensed music manifest entry for a bed.')

    sfx = OUT / 'sfx_bus.wav'
    if not sfx.exists():
        sfx = OUT / 'silence_sfx.wav'; silence(sfx, dur)

    # Voice starts after a short visual breath. The end is padded only to timeline length;
    # tail is deliberately short (0.6s), so the video never hangs in silence.
    lead_ms = int(lead * 1000)
    fade_in = min(.45, max(.08, dur / 8))
    fade_out = min(.75, max(.12, tail + .15))
    outro_start = max(0, dur - fade_out)
    filt = (
        f'[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=-4dB,highpass=f=80,'
        f'adelay={lead_ms}|{lead_ms},apad,atrim=0:{fnum(dur)},loudnorm=I=-16:TP=-1.5:LRA=7[vo];'
        f'[vo]asplit=2[vo_main][vo_key];'
        f'[1:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2000000000,'
        f'atrim=0:{fnum(dur)},afade=t=in:d={fnum(fade_in)},'
        f'afade=t=out:st={fnum(outro_start)}:d={fnum(fade_out)},volume=-1dB,loudnorm=I=-29:TP=-6:LRA=8[mus];'
        f'[mus][vo_key]sidechaincompress=threshold=0.045:ratio=5:attack=80:release=360[mus_d];'
        f'[2:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{fnum(dur)},volume=-3dB[sfx];'
        f'[vo_main][mus_d][sfx]amix=inputs=3:duration=longest:normalize=0,'
        f'atrim=0:{fnum(dur)},alimiter=limit=0.891,loudnorm=I=-14:TP=-1:LRA=9[out]'
    )
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(voice),'-i',str(music),'-i',str(sfx),
           '-filter_complex',filt,'-map','[out]','-ar','48000','-ac','2',str(OUT/'mix.wav')]
    print('Mixing:', {'duration':round(dur,3),'lead':lead,'tail':tail,'music':music.name,'sfx':sfx.name})
    subprocess.check_call(cmd)
    mix = OUT / 'mix.wav'
    if not mix.exists() or mix.stat().st_size <= 44: sys.exit('mix.wav was not created')
    print('Created', mix, f'({mix.stat().st_size} bytes)')


if __name__ == '__main__': main()
