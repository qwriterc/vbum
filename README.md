# vbum — Editorial Collage Explainer

GitHub + Colab pipeline that turns an English script into a horizontal 16:9 archival editorial-collage explainer video.

Voice by Chatterbox. Only licensed archival images, licensed music and licensed SFX. No generated music or SFX. Video length comes from the narration, not a fixed number.

## Defaults

- Format: 16:9 horizontal only
- Canvas: 1280x720 logical, 1600x900 output, 30 fps
- Voice: Chatterbox English (default voice)
- Length: derived from final narration duration
- Licence policy: Public Domain, CC0, CC BY, or equivalent commercial-safe
- Render: Colab, T4 GPU required by default

## Quick start (Colab)

1. Open `colab/render_editorial_collage.ipynb`.
2. Runtime > Change runtime type > GPU (T4).
3. Run all cells. The notebook stops if the GPU is not a T4.

## Write a script

Edit `content/script.md`. Each beat is a YAML header fenced by `---`, then one English narration line:

```
---
beat: hook
onscreen: "A STEEL BOX"
highlight: "STEEL BOX"
assets: ["dock_breakbulk_01"]
move: scene
sfx: ["paper_drop", "whip"]
---
In 1956, moving cargo across an ocean cost more than almost anything else in trade.
```

Rules: English only, one sentence per beat where possible, 6-10 beats, no beat over ~9 s, `move: continuous` to build on the same scene, `move: scene` for a new time/place/reveal.

## Motion system

Two files, one system:

| File | What it gives |
|---|---|
| `src/lib/motion.js` | 48 authored entrances, 12 emphasis loops, 10 exits, 8 scene transitions, 30 easing curves |
| `src/lib/motion_compose.js` | a layered composer plus 38 more authored entrances built on it |

**86 authored entrances. 100,800 reachable generated combinations.**

The composer builds an entrance from six independent layers:

| Layer | Options |
|---|---|
| axis — where it enters from | 12 (left, right, top, bottom, 4 diagonals, farLeft, farRight, deep, none) |
| dynamic — how it travels | 10 (glide, snap, settle, bounce, spring, elastic, ease, rush, soft, heavy) |
| spin — rotation on arrival | 7 |
| scale — size on arrival | 6 |
| skew — shear on arrival | 5 |
| flutter — wobble while moving | 4 |

`12 × 10 × 7 × 6 × 5 × 4 = 100,800`, every one deterministic and medium-true.

```js
MOTION.compose({ axis: 'bl', dynamic: 'settle', spin: 'tiltR', scale: 'swell' });
MOTION.auto(42, true);                 // seeded, calmer variant
MOTION.recipeName(MOTION.recipe(42));  // "bl+settle+tiltR+swell"
```

`tools/build_timeline.py` seeds itself from the project title, alternates authored and generated entrances, and **never reuses an entrance inside one video**. `tools/quality_check.py` fails the build if one repeats. Two different scripts therefore get visibly different motion design with no manual work.

Preview everything: open `src/motion_gallery.html` in a browser. Full details in `docs/MOTION.md`.

Licensing: the library is original code. Its naming follows MIT-licensed projects (Magic Animations, AnimXYZ, Animate Plus, Motion). Animate.css was deliberately not used because v4 is under the Hippocratic License 2.1, not MIT. See `THIRD_PARTY_NOTICES.md`.

## Assets

Allowed licences: Public Domain, PD-Mark, CC0, CC BY, US Government Work, commercial-use + modification-allowed.
Blocked: CC BY-NC, CC BY-ND, CC BY-NC-ND, personal-use-only, unknown, or any asset without a source page.

Every asset needs id, file, source page, source name, licence, author, SHA-256. Run `python tools/validate_assets.py` before rendering.

Music and SFX are never generated. Put licensed files in `assets/music/` and `assets/sfx/`, then add them to `content/assets.manifest.json`.

## Voice

Default Chatterbox voice unless `config/voice.json` sets `reference_wav` with `consent: true`. Do not clone a real person's voice without consent.

## Pipeline steps

```
npm run plan
npm run assets
npm run voice
npm run timeline
python tools/quality_check.py
npm run frames
npm run audio
npm run mux
npm run credits
```

## Outputs

```
output/final.mp4
output/mix.wav
output/credits.txt
output/assets.used.json
content/timeline.json
```

## Note on the T4 GPU

The T4 speeds up Chatterbox and alignment. Canvas rendering in headless Chrome is mostly CPU-bound; do not expect the GPU to make drawing itself dramatically faster.

## Code licence

Code is MIT. Third-party media are not covered by MIT. See `THIRD_PARTY_NOTICES.md` and `output/credits.txt`.
