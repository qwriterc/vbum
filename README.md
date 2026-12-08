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

## Motion system

Every move is a deterministic Canvas transform. The registry combines original motion code, generated combinations, and ports from five MIT-licensed animation libraries.

| Category | Original | Ported (MIT) | Total |
|---|---:|---:|---:|
| Named entrances | 86 | 109 | **195** |
| Emphasis loops | 12 | 18 | **30** |
| Exits | 10 | 11 | **21** |
| Scene transitions | 8 | 0 | **8** |
| Easing curves | 32 | 0 | **32** |
| Generated entrance combinations | 100,800 | 0 | **100,800** |

The 32 easing curves are `linear`, 30 standard family variants, and the custom `paperSettle` curve.

### Ported libraries

| Library | Version used | Licence | Prefix | Moves |
|---|---|---|---|---:|
| Animate.css | 3.7.2, last MIT release | MIT, Daniel Eden | `ac` | 55 |
| Magic Animations | `dist/magic.css` | MIT, Christian Pucci | `mg` | 29 |
| Vivify | `vivify.css` | MIT, Martin Knize | `vv` | 28 |
| Tuesday | `build/tuesday.css` | MIT, Shakr Media | `td` | 18 |
| Woah.css | 1.0 | MIT, Joe Rezendes | `wh` | 8 |

Animate.css 4.x is not used. Copyright and permission notices are retained in `THIRD_PARTY_NOTICES.md`.

### Validation

Run these before rendering:

```bash
node tools/check_motion.js
python -m py_compile tools/*.py
python tools/quality_check.py
```

Expected motion result:

```text
motion registry OK: 195 entrances, 30 emphasis, 21 exits, 8 transitions, 32 easings, 100,800 generated
```

Preview the registry in `src/motion_gallery.html`.

## Write a script

Edit `content/script.md`. Use 6–10 beats, keep each beat below about 9 seconds, and choose `move: continuous` or `move: scene` according to the story.

## Assets

Allowed licences: Public Domain, PD-Mark, CC0, CC BY and US Government Work. Assets without a source page, author, licence and SHA-256 are rejected.

Music and SFX are never generated. Put licensed files in `assets/music/` and `assets/sfx/`, then record them in `content/assets.manifest.json`.

## Pipeline

```text
00_check → 01_plan → 02_assets → 03_voice → 04_align → 05_timeline → 06_storyboard → 07_frames → 08_audio → 09_mux → 10_finish
```

## Outputs

```text
output/final.mp4
output/mix.wav
output/credits.txt
output/assets.used.json
content/timeline.json
```

## Performance note

The T4 accelerates Chatterbox, alignment and NVENC encoding. Headless Chrome Canvas drawing remains mostly CPU-bound.

## Licence

Code is MIT. Third-party media are excluded. See `THIRD_PARTY_NOTICES.md` and `output/credits.txt`.
