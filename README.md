# vbum — Editorial Collage Explainer

GitHub + Colab pipeline that turns an English script into a horizontal 16:9 archival editorial-collage explainer video.

Voice by Chatterbox. Only licensed archival images, licensed music and licensed SFX. No generated music or SFX. Video length comes from the narration, not a fixed number.

## Defaults

- Format: 16:9 horizontal only
- Canvas: 1280x720 logical, 1920x1080 output, 30 fps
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

Code is MIT. Third-party media are not covered by MIT. See `output/credits.txt`.
