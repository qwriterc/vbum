# Third-party notices

The vbum code is MIT. This file records the outside work that influenced or ships with it.

## Motion library (`src/lib/motion.js`)

`src/lib/motion.js` is an **original Canvas implementation written for this repository**. No source
code was copied from any third-party project. It is a set of pure functions of normalised progress
`u` that return 2D transforms, which is a different technique from CSS `@keyframes` or DOM/WAAPI
animation.

The naming conventions and the general motion vocabulary (slide, zoom, roll, flip, jello,
rubber band, tada, wobble, head shake and so on) follow conventions established by open-source
motion libraries. The ones consulted, all under the MIT licence, are listed below. MIT permits
commercial use, modification and distribution.

### Magic Animations CSS
- Repository: https://github.com/miniMAC/magic
- Licence: MIT
- Copyright (c) 2022 Christian Pucci

### AnimXYZ
- Repository: https://github.com/ingram-projects/animxyz
- Licence: MIT
- Copyright (c) 2019-present Ingram Projects; Miles Ingram, Mattan Ingram

### Animate Plus
- Repository: https://github.com/bendc/animateplus
- Licence: MIT
- Copyright (c) 2017-2018 Benjamin De Cock

### Motion (motion.dev)
- Repository: https://github.com/motiondivision/motion
- Licence: MIT
- Copyright (c) 2024 Motion B.V.

MIT licence text (applies to all four projects above):

```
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

## Deliberately NOT used

### Animate.css
- Repository: https://github.com/animate-css/animate.css
- Licence: **Hippocratic License 2.1** (not MIT, despite being widely described as MIT)

Animate.css was checked and rejected for this repository. Version 4.x is distributed under the
Hippocratic License 2.1, which adds ethical-use conditions, a notice requirement and an arbitration
clause. Those terms are not compatible with the "commercial-safe, no extra obligations" policy this
project applies to every asset it ships. No Animate.css code, keyframes or CSS is present in vbum.

## Easing functions

The easing curves in `src/lib/motion.js` (quad, cubic, quart, quint, sine, expo, circ, back,
elastic, bounce) are the standard Robert Penner easing equations. These are published as
mathematical formulas in the public domain and are reimplemented here in normalised `f(0)=0,
f(1)=1` form.

## Runtime dependencies

| Package | Licence | Used for |
|---|---|---|
| puppeteer | Apache-2.0 | headless Chrome frame capture |
| ffmpeg (system) | LGPL-2.1 / GPL-2.0 depending on build | audio mix and video mux |
| PyTorch, torchaudio | BSD-3-Clause | Chatterbox inference |
| Chatterbox TTS | MIT | narration |
| WhisperX | BSD-4-Clause (see upstream) | word-level alignment |
| requests, PyYAML, numpy, soundfile | Apache-2.0 / MIT / BSD | tooling |

## Media

No media ships in this repository. Images, music and sound effects are fetched at build time and
recorded in `content/assets.manifest.json`, then credited in `output/credits.txt`. Only Public
Domain, PD-Mark, CC0, CC BY and US Government Work assets are permitted;
`tools/validate_assets.py` fails the build on anything else.
