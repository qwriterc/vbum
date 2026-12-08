#!/usr/bin/env python3
"""Build a varied, non-overlapping editorial-collage timeline from the real voice durations.

Motion selection uses the full motion system:
  - 86 authored entrances (48 in motion.js + 38 in motion_compose.js)
  - generated entrances "auto:aNN" / "auto:cNN" from the composer (100,800 reachable combos)
Each video is seeded from its title, so two different scripts get different motion, and no
entrance is ever used twice inside one video.
"""
import json
import pathlib
import re
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

SCENES = {
    # photo: x y w h rot, headline: x y rot, label: x y, camera
    'hook':     ((690, 390, 720, 420, -0.035), (335, 158, -0.018), (72, 640),  {'x': -18, 'y': 0,  'z': 1.02}),
    'problem':  ((424, 398, 610, 410,  0.026), (852, 150,  0.014), (732, 632), {'x':  34, 'y': 8,  'z': 1.07}),
    'cost':     ((705, 410, 560, 370, -0.018), (318, 190, -0.012), (84,  634), {'x': -44, 'y': 16, 'z': 1.11}),
    'idea':     ((370, 374, 590, 392,  0.018), (846, 180,  0.025), (724, 622), {'x':  48, 'y': -8, 'z': 1.04}),
    'event':    ((644, 380, 760, 438, -0.012), (642, 128, -0.008), (82,  638), {'x':   0, 'y': -20,'z': 1.10}),
    'payoff':   ((382, 388, 610, 405,  0.032), (832, 196,  0.012), (724, 638), {'x':  55, 'y': 10, 'z': 1.13}),
    'spread':   ((680, 392, 720, 430,  0.018), (348, 152, -0.020), (78,  630), {'x': -58, 'y': -4, 'z': 1.08}),
    'takeaway': ((648, 388, 640, 395, -0.026), (640, 164,  0.000), (84,  632), {'x':   0, 'y': 0,  'z': 1.02}),
}

# Authored entrances from src/lib/motion.js (curated subset suitable for photos).
BASE_MOVES = [
    'slideLeft', 'drop', 'slideRight', 'stackLand', 'zoomSnap', 'deckShuffle', 'pinboard',
    'flutterIn', 'tumbleIn', 'pasteDown', 'rollInLeft', 'cornerPeel', 'dollyIn', 'tearOn',
    'clipPin', 'swingIn', 'slideDiagBL', 'developPrint', 'rollInRight', 'tapeHinge',
    'dropHeavy', 'dropTilt', 'slideUp', 'slideDiagTR', 'pivotCorner', 'foldOpen', 'ghostIn', 'scanDown'
]
# Authored entrances from src/lib/motion_compose.js (must match the NEW table exactly).
COMPOSED_MOVES = [
    'driftLeftSettle', 'driftRightSettle', 'slamTop', 'slamBottom', 'springTL', 'springTR',
    'springBL', 'springBR', 'castLeft', 'castRight', 'flutterDrop', 'flutterRise', 'tossInL',
    'tossInR', 'pressStamp', 'descendZoom', 'riseZoom', 'peelInL', 'peelInR', 'leanInL', 'leanInR',
    'foldInV', 'bounceTL', 'bounceTR', 'elasticLeft', 'elasticRight', 'elasticTop', 'glideGrowL',
    'glideGrowR', 'snapPopTop', 'snapPopBottom', 'settleTiltL', 'settleTiltR', 'swoopInL',
    'swoopInR', 'jitterIn', 'softRise', 'softFall'
]
AUTHORED = BASE_MOVES + COMPOSED_MOVES

HEADLINE_MOVES = [
    'stampDown', 'slideDown', 'popIn', 'scaleX', 'cardFlip', 'zoomSnap', 'tearOn', 'foldOpen',
    'fadeDown', 'pasteDown', 'whipIn', 'pressStamp', 'snapPopTop', 'leanInL', 'peelInR',
    'elasticTop', 'softFall', 'foldInV', 'leanInR', 'scaleY'
]
LABEL_MOVES = ['tearOn', 'leanInL', 'fadeUp', 'pasteDown', 'scaleX', 'softRise', 'peelInL', 'slideLeft']
TRANSITIONS = ['whip', 'sheetUp', 'tearWipe', 'pageTurn', 'shutter', 'iris', 'flash', 'inkBleed']
EMPHASIS = ['driftFloat', 'breathe', 'swing', 'driftFloat', 'breathe']


def words(s):
    return re.findall(r"[A-Za-z0-9$.'-]+", s or '')


def find_phrase_time(beat_text, phrase, start, duration):
    if not phrase:
        return start + min(0.55, duration * 0.35), 0.45
    toks = [t.lower().strip(".,;:!?'") for t in words(beat_text)]
    target = [t.lower().strip(".,;:!?'") for t in words(phrase)]
    if not target or not toks:
        return start + min(0.55, duration * 0.35), 0.45
    for i in range(0, len(toks) - len(target) + 1):
        if toks[i:i + len(target)] == target:
            a = start + duration * (i / max(1, len(toks)))
            b = start + duration * ((i + len(target)) / max(1, len(toks)))
            return max(start, a - 0.04), max(0.35, b - a + 0.12)
    return start + min(0.65, duration * 0.45), 0.55


class MotionPicker:
    """Hands out entrances that never repeat inside one video."""

    def __init__(self, seed):
        self.seed = seed
        self.used = set()
        self.cursor = seed % len(AUTHORED)
        self.auto_n = seed % 5000

    def authored(self):
        for _ in range(len(AUTHORED)):
            m = AUTHORED[self.cursor % len(AUTHORED)]
            self.cursor += 7  # stride 7 is coprime with the list length, so it visits everything
            if m not in self.used:
                self.used.add(m)
                return m
        return self.generated(calm=True)

    def generated(self, calm):
        self.auto_n += 1
        m = f"auto:{'c' if calm else 'a'}{self.auto_n}"
        self.used.add(m)
        return m

    def main_photo(self, i):
        # Alternate authored and calm generated moves so neighbouring beats differ in kind.
        return self.authored() if i % 2 == 0 else self.generated(calm=True)

    def secondary_photo(self):
        return self.generated(calm=False)


def main():
    cfg = json.loads((ROOT / 'config/project.json').read_text())
    src = json.loads((ROOT / 'content/beats.json').read_text())['beats']
    vm = json.loads((ROOT / 'output/voice.json').read_text())
    lead = float(cfg['timing'].get('lead_in_s', .35))
    min_gap = float(cfg['timing'].get('min_gap_between_beats_s', .08))
    max_gap = float(cfg['timing'].get('max_gap_between_beats_s', .32))
    hold = float(cfg['timing'].get('takeaway_hold_s', .6))
    tail = float(cfg['timing'].get('tail_out_s', .6))

    seed = zlib.crc32(cfg.get('title', 'vbum').encode('utf-8')) & 0xFFFF
    picker = MotionPicker(seed)
    head_off = seed % len(HEADLINE_MOVES)

    cur = lead
    out = []
    n = len(src)
    for i, b in enumerate(src):
        beat_id = b['beat']
        role = beat_id if beat_id in SCENES else ('takeaway' if i == n - 1 else 'problem')
        (photo, head, label, cam) = SCENES[role]
        px, py, pw, ph, pr = photo
        hx, hy, hr = head
        lx, ly = label
        d = float(vm['beats'][i]['duration'])
        scene_cut = b.get('move') == 'scene' and i > 0
        gap = min(max_gap, max(min_gap, .24 if scene_cut else .09))
        start = cur
        end = start + d + gap + (hold if i == n - 1 else 0)
        main_move = picker.main_photo(i)

        photos = []
        for k, aid in enumerate(b.get('assets', [])[:2]):
            scale = 1.0 if k == 0 else .58
            ox = 0 if k == 0 else (-245 if i % 2 else 245)
            oy = 0 if k == 0 else (140 if role not in ('hook', 'event') else 168)
            x, y = px + ox, py + oy
            ww, hh = int(pw * scale), int(ph * scale)
            rot = pr + (0 if k == 0 else (-.075 if i % 2 else .07))
            photos.append({
                'id': aid,
                'at': round(start - .10 + k * .16, 4),
                'x': round(x, 2), 'y': round(y, 2),
                'w': ww, 'h': hh, 'rot': round(rot, 4),
                'move': main_move if k == 0 else picker.secondary_photo(),
                'dur': round(.44 + (i % 3) * .04 + k * .05, 3),
                'dist': 240 + (i % 4) * 55,
                'spin': round((-.12 if i % 2 else .12) * (1 if k == 0 else .7), 3),
                'dir': -1 if i % 2 else 1,
                'emphasis': {'move': EMPHASIS[i % len(EMPHASIS)], 'period': 4.2 + (i % 3) * .6, 'amt': 2.4 if EMPHASIS[i % len(EMPHASIS)] == 'driftFloat' else .01, 'cycles': 2} if k == 0 else None,
                'tape': [[-ww * .33, -hh * .49, -.09], [ww * .33, -hh * .49, .07]] if k == 0 else [[0, -hh * .50, .02]]
            })

        num = bool(b.get('number'))
        headline_text = b.get('number') or b.get('onscreen', '').upper()
        headline_at = start + (.18 if i else .28)
        hi_at, hi_dur = find_phrase_time(b.get('narration', ''), b.get('highlight'), start, d)
        head_move = 'stampDown' if num else HEADLINE_MOVES[(head_off + i * 3) % len(HEADLINE_MOVES)]

        arrows = []
        if photos and not num:
            arrows.append({
                'at': round(start + min(.75, d * .35), 4),
                'dur': round(max(.45, min(.90, d * .22)), 3),
                'a': [hx + (-180 if hx > px else 190), hy + 88],
                'c': [(hx + px) / 2, (hy + py) / 2 - 55],
                'b': [px + (-pw * .18 if hx > px else pw * .18), py - ph * .10]
            })

        item = {
            'index': i,
            'id': beat_id,
            'move': b.get('move', 'continuous'),
            'entry': main_move,
            'transition': TRANSITIONS[(seed + i) % len(TRANSITIONS)] if scene_cut else None,
            'in': round(start, 4), 'out': round(end, 4),
            'narration': b['narration'], 'number': num,
            'photos': photos,
            'headline': {
                'text': headline_text, 'x': hx, 'y': hy, 'rot': hr,
                'at': round(headline_at, 4),
                'move': head_move,
                'invert': i == 0 or i == n - 1 or role == 'event',
                'torn': [0, 1, 0, 1]
            },
            'highlight': b.get('highlight'),
            'highlight_at': round(hi_at, 4),
            'highlight_dur': round(hi_dur, 4),
            'sublabel': {'text': b['sublabel'], 'x': lx, 'y': ly, 'at': round(start + min(.48, d * .32), 4), 'move': LABEL_MOVES[i % len(LABEL_MOVES)]} if b.get('sublabel') else None,
            'arrows': arrows,
            'ring': {'x': hx, 'y': hy + 8, 'rx': 158, 'ry': 64, 'at': round(headline_at + .24, 4), 'dur': .46} if num else None,
            'cam': cam,
            'sfx': b.get('sfx', [])
        }
        out.append(item)
        cur = end

    tl = {
        'title': cfg['title'],
        'header': 'ARCHIVAL COLLAGE EXPLAINER',
        'duration': round(cur + tail, 4),
        'fps': cfg['output']['fps'],
        'motion_library': {
            'seed': seed,
            'authored_entrances': 86,
            'generated_combinations': 100800,
            'emphasis': 12, 'exits': 10, 'transitions': 8, 'easings': 30,
            'source': 'src/lib/motion.js + src/lib/motion_compose.js'
        },
        'beats': out
    }
    (ROOT / 'content/timeline.json').write_text(json.dumps(tl, indent=2))
    print('duration', tl['duration'])
    for bb in out:
        sec = [p['move'] for p in bb['photos'][1:]]
        print(f"  {bb['id']:<10} photo:{bb['entry']:<18} headline:{bb['headline']['move']:<12}"
              + (f" second:{sec[0]}" if sec else '')
              + (f" transition:{bb['transition']}" if bb['transition'] else ''))
    print('motion: 86 authored entrances + 100,800 generated combos, 12 emphasis, 10 exits, 8 transitions, 30 easings')


if __name__ == '__main__':
    main()
