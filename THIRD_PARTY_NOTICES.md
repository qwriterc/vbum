# Third-party notices

The vbum code is MIT. This file records every outside project whose code, keyframes or conventions were used, what was taken from each, and why it is permitted for commercial distribution.

The motion system has two relationships to third-party work:

1. **`src/lib/motion.js` and `src/lib/motion_compose.js`** are original Canvas code. No third-party keyframe values or source code were copied.
2. **`src/lib/motion_ports.js`** contains derivative Canvas ports of keyframe values from five MIT-licensed CSS animation libraries.

## Ported motion library: 138 moves

`src/lib/motion_ports.js` translates CSS keyframe stops into deterministic Canvas transform functions. `src/lib/motion_ports_normalize.js` removes four duplicate Vivify entrance registrations so every ported motion belongs to one semantic category.

| Category | Count |
|---|---:|
| Entrances | 109 |
| Emphasis loops | 18 |
| Exits | 11 |
| **Total ported moves** | **138** |

All five upstream projects use the MIT licence, which permits use, modification, sublicensing and commercial distribution as long as the copyright and permission notice are retained.

### 1. Animate.css 3.7.2 only

- Repository: https://github.com/animate-css/animate.css
- Source tag: https://github.com/animate-css/animate.css/tree/3.7.2
- Licence: MIT
- Copyright (c) 2019 Daniel Eden
- Ported moves: 55 total, comprising 34 entrances, 11 emphasis loops and 10 exits.

Only version 3.7.2 is used. No Animate.css 4.x code is present.

### 2. Magic Animations CSS

- Repository: https://github.com/miniMAC/magic
- Licence: MIT
- Copyright (c) 2022 Christian Pucci
- Ported moves: 29 entrances.

### 3. Vivify

- Repository: https://github.com/Martz90/vivify
- Licence: MIT
- Copyright (c) 2017 Martin Knize
- Ported moves: 28 total, comprising 24 entrances and 4 emphasis loops.

### 4. Tuesday

- Repository: https://github.com/shakrmedia/tuesday
- Licence: MIT
- Copyright (c) 2015-2020 Shakr Media Co., Ltd.
- Ported moves: 18 entrances.

### 5. Woah.css

- Repository: https://github.com/joerez/Woah.css
- Licence: MIT
- Copyright (c) 2018 Joe Rezendes
- Ported moves: 8 total, comprising 4 entrances, 3 emphasis loops and 1 exit.

Woah.css motions are normalised to a single 0..1 cycle so they can be composed safely with the timeline.

## MIT licence text

The following permission notice applies to the five projects above. Each copyright holder is identified in its entry.

```text
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Original motion library

`src/lib/motion.js` and `src/lib/motion_compose.js` are original Canvas implementations written for this repository. They provide 86 named entrances, 12 emphasis loops, 10 exits, 8 scene transitions, 30 easing curves and 100,800 deterministic generated entrance combinations.

Naming conventions and general motion vocabulary were consulted from these MIT projects, without copying their source or keyframe values:

- AnimXYZ, Copyright (c) 2019-present Ingram Projects: https://github.com/ingram-projects/animxyz
- Animate Plus, Copyright (c) 2017-2018 Benjamin De Cock: https://github.com/bendc/animateplus
- Motion, Copyright (c) 2024 Motion B.V.: https://github.com/motiondivision/motion

## Easing functions

The easing curves in `src/lib/motion.js` use standard Robert Penner mathematical easing formulas, reimplemented in normalised `f(0)=0, f(1)=1` form.

## Motion summary

| File | Nature | Source relationship |
|---|---|---|
| `motion.js` | Original | naming conventions only |
| `motion_compose.js` | Original | no outside source |
| `motion_ports.js` | Derivative ports | five MIT libraries listed above |
| `motion_ports_normalize.js` | Original integration code | category normalisation |
| `motion_registry_runtime.js` | Original integration code | routes all registered motions into rendering |

## Runtime dependencies

| Package | Licence | Used for |
|---|---|---|
| Puppeteer | Apache-2.0 | headless Chrome frame capture |
| FFmpeg system build | LGPL-2.1/GPL-2.0 depending on build | audio mix and video mux |
| PyTorch and torchaudio | BSD-3-Clause | Chatterbox inference |
| Chatterbox TTS | MIT | narration |
| WhisperX | upstream licence applies | word-level alignment |
| requests, PyYAML, NumPy, soundfile | Apache-2.0/MIT/BSD | tooling |

## Media

No third-party media ships in the repository. Images, music and sound effects are fetched or supplied at build time and recorded in `content/assets.manifest.json`, then credited in `output/credits.txt`.

Allowed media licences: Public Domain, PD-Mark, CC0, CC BY and US Government Work. `tools/validate_assets.py` blocks unsupported or undocumented media.