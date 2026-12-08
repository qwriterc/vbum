# Third-party notices

The vbum code is MIT. This file records outside projects whose keyframes or conventions were used.

## Ported motion library: 138 moves

`src/lib/motion_ports.js` translates MIT-licensed CSS keyframes into deterministic Canvas transforms. `src/lib/motion_ports_normalize.js` removes duplicate semantic registrations.

| Category | Count |
|---|---:|
| Entrances | 109 |
| Emphasis loops | 18 |
| Exits | 11 |
| **Total** | **138** |

### Animate.css 3.7.2 only

- Source: https://github.com/animate-css/animate.css/tree/3.7.2
- Licence: MIT
- Copyright (c) 2019 Daniel Eden
- Ported: 34 entrances, 11 emphasis loops, 10 exits

No Animate.css 4.x code is used.

### Magic Animations

- Source: https://github.com/miniMAC/magic
- Licence: MIT
- Copyright (c) 2022 Christian Pucci
- Ported: 29 entrances

### Vivify

- Source: https://github.com/Martz90/vivify
- Licence: MIT
- Copyright (c) 2017 Martin Knize
- Ported: 24 entrances, 4 emphasis loops

### Tuesday

- Source: https://github.com/shakrmedia/tuesday
- Licence: MIT
- Copyright (c) 2015–2020 Shakr Media Co., Ltd.
- Ported: 18 entrances

### Woah.css

- Source: https://github.com/joerez/Woah.css
- Licence: MIT
- Copyright (c) 2018 Joe Rezendes
- Ported: 4 entrances, 3 emphasis loops, 1 exit

## MIT permission notice

The following notice applies to the five projects above:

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

## Original motion code

`src/lib/motion.js`, `motion_compose.js`, `motion_ports_normalize.js` and `motion_registry_runtime.js` are original integration code for this repository. They provide 86 original named entrances, 12 emphasis loops, 10 exits, 8 transitions, 32 easing curves and 100,800 generated entrance combinations.

The 32 easings comprise `linear`, 30 standard family variants and the original `paperSettle` curve. Standard Robert Penner easing formulas were reimplemented in normalised mathematical form.

General naming conventions were consulted from:

- AnimXYZ: https://github.com/ingram-projects/animxyz
- Animate Plus: https://github.com/bendc/animateplus
- Motion: https://github.com/motiondivision/motion

## Runtime dependencies

| Package | Licence | Used for |
|---|---|---|
| Puppeteer | Apache-2.0 | headless Chrome frame capture |
| FFmpeg | LGPL-2.1/GPL-2.0 depending on build | audio mix and mux |
| PyTorch and torchaudio | BSD-3-Clause | Chatterbox inference |
| Chatterbox TTS | MIT | narration |
| WhisperX | upstream licence applies | word alignment |
| requests, PyYAML, NumPy, soundfile | Apache-2.0/MIT/BSD | tooling |

## Media

No third-party media ships in the repository. Build-time assets are recorded in `content/assets.manifest.json` and credited in `output/credits.txt`.
