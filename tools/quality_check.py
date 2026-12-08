#!/usr/bin/env python3
"""Pre-render quality gate: collisions, safe area, timing, motion variety, audio/timeline agreement."""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def probe(p):
    try:
        return float(subprocess.check_output([
            'ffprobe','-v','error','-show_entries','format=duration',
            '-of','default=noprint_wrappers=1:nokey=1',str(p)
        ], text=True).strip())
    except Exception:
        return None


def overlap(a, b, pad=18):
    return not (a[0]+a[2]+pad < b[0] or b[0]+b[2]+pad < a[0] or
                a[1]+a[3]+pad < b[1] or b[1]+b[3]+pad < a[1])


def main():
    tlp = ROOT/'content/timeline.json'
    if not tlp.exists(): sys.exit('Missing timeline.json')
    tl = json.loads(tlp.read_text())
    errors, warnings = [], []

    last_out = -1
    used_moves = {}
    prev_head = None
    for b in tl['beats']:
        if b['in'] < last_out - .001:
            errors.append(f"{b['id']}: starts before previous beat ends")
        if b['out'] <= b['in']:
            errors.append(f"{b['id']}: invalid duration")
        last_out = b['out']

        # Motion variety: no photo entrance may repeat inside one video.
        for p in b.get('photos', []):
            m = p.get('move')
            if m in used_moves:
                errors.append(f"{b['id']}: photo entrance '{m}' already used in beat '{used_moves[m]}'")
            else:
                used_moves[m] = b['id']
        hm = (b.get('headline') or {}).get('move')
        if hm and hm == prev_head and not b.get('number'):
            warnings.append(f"{b['id']}: headline entrance '{hm}' repeats the previous beat")
        prev_head = hm

        h = b.get('headline')
        if h:
            text = str(h.get('text',''))
            px = 168 if b.get('number') else min(108, max(48, 760/max(1,len(text))/.53))
            hw = min(720, max(210, len(text)*px*.52)); hh = px*.96
            hb = (h['x']-hw/2, h['y']-hh*.62, hw, hh)
            for p in b.get('photos',[]):
                pb = (p['x']-p['w']/2-18,p['y']-p['h']/2-18,p['w']+36,p['h']+36)
                if overlap(hb,pb,8):
                    warnings.append(f"{b['id']}: headline is close to photo {p['id']} (intentional overlap must stay readable)")
                if pb[0] < -80 or pb[1] < -80 or pb[0]+pb[2] > 1360 or pb[1]+pb[3] > 800:
                    warnings.append(f"{b['id']}: photo {p['id']} extends far outside canvas")

        if b.get('highlight_at',b['in']) > b['out']:
            errors.append(f"{b['id']}: highlight occurs after beat")

    voice = probe(ROOT/'output/voice.wav')
    if voice is not None:
        lead = tl['beats'][0]['in'] if tl['beats'] else 0
        excess = tl['duration'] - (lead + voice)
        if excess > 2.0:
            errors.append(f'Timeline has {excess:.2f}s beyond voice; dead-air risk')
        elif excess > 1.4:
            warnings.append(f'Timeline has {excess:.2f}s beyond voice')

    for x in warnings: print('WARN ',x)
    for x in errors: print('ERROR',x)
    if errors: sys.exit(f'{len(errors)} blocking quality problem(s)')
    print(f'Quality gate passed: {len(tl["beats"])} beats, {len(used_moves)} unique photo entrances, '
          f'{len(warnings)} non-blocking warning(s), duration {tl["duration"]:.2f}s')


if __name__=='__main__': main()
