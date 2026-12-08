# Third-party notices

The vbum code is MIT. This file records every outside project whose code, keyframes or
conventions were used, what was taken from each, and why each one is safe to ship commercially.

The motion system has two parts with two different relationships to third-party work:

1. **`src/lib/motion.js` + `src/lib/motion_compose.js`** — original code, inspired only by naming
   conventions (see "Original motion library" below). No keyframe values were copied.
2. **`src/lib/motion_ports.js`** — explicit **derivative ports**: real keyframe values translated
   from five MIT-licensed CSS animation libraries into Canvas transform functions. This is a
   deliberate, licensed reuse, not an original design. It is documented in full below.

---

## Ported motion library (`src/lib/motion_ports.js`) — 120 moves

Each move in this file is a Canvas re-implementation of a specific `@keyframes` rule published by
one of the five projects below. The technique (`kf()` in that file) rebuilds the same offset/value
stops CSS uses, interpolated with the same timing feel, and returns a 2D transform instead of a
DOM style. All five source licences are MIT, which explicitly permits use, modification,
sublicensing and commercial distribution, provided the original copyright notice is retained —
which is why it is reproduced for each project below and the full text is included once at the
end of this section.

### 1. Animate.css — version 3.7.2 only
- Repository: https://github.com/animate-css/animate.css
- Tag used: `3.7.2` — https://github.com/animate-css/animate.css/tree/3.7.2
- Licence: **MIT**
- Copyright (c) 2019 Daniel Eden
- 44 keyframes ported: bounceIn family, fadeIn family, flipInX/Y, lightSpeedIn family, rotateIn
  family, rollIn, jackInTheBox, zoomIn family, slideIn family, plus the attention-seeker keyframes
  (bounce, flash, pulse, rubberBand, shake, headShake, swing, tada, wobble, jello, heartBeat) and
  the exit keyframes (fadeOut family, zoomOut, rotateOut, rollOut, hinge, bounceOut).

**Important version note.** Animate.css versions 4.0 and later moved to the Hippocratic License
2.1, which adds ethical-use conditions, a notice requirement and an arbitration clause that this
project's "commercial-safe, no extra obligations" asset policy does not accept. **Only the 3.7.2
tag is used here**, confirmed MIT by reading its `LICENSE` file directly at that tag. No code from
any 4.x release is present anywhere in this repository.

### 2. Magic Animations CSS
- Repository: https://github.com/miniMAC/magic
- Licence: **MIT**
- Copyright (c) 2022 Christian Pucci
- 29 keyframes ported: puffIn, vanishIn, the openUp/openDown/perspective/rotate direction sets,
  the slide set, foolishIn, twisterInDown/Up, swap, swashIn, tinIn, boingInUp, and the spaceIn
  direction set.

### 3. Vivify
- Repository: https://github.com/Martz90/vivify
- Licence: **MIT**
- Copyright (c) 2017 Martin Knize
- 24 keyframes ported: the popIn direction set, the fadeIn direction set, dropIn top/bottom,
  flipInX/Y, rollInLeft/Right, swoopInLeft/Right, shrinkIn, growIn, spinIn, the slideIn direction
  set, pulsate, flash, shakeX/Y.

### 4. Tuesday
- Repository: https://github.com/shakrmedia/tuesday
- Licence: **MIT**
- Copyright (c) 2015-2020 Shakr Media Co., Ltd.
- 18 keyframes ported: fadeIn direction set, expandIn / expandInBounce, shrinkIn /
  shrinkInBounce, stampIn / stampInSwing, swingIn, hingeFlipIn, dropInLeft/Right, plopIn /
  plopInDown / plopInUp.

### 5. Woah.css
- Repository: https://github.com/joerez/Woah.css
- Licence: **MIT**
- Copyright (c) 2018 Joe Rezendes
- 8 keyframes ported: spiralIn/Out, pendulum, rubberBounce, slinky, jelly, vortex, tumbleDown.
  Woah.css's keyframes loop or run long by design; the ports normalise each to a single 0..1 cycle
  so they compose cleanly with the rest of the timeline.

### MIT licence text
Applies to all five projects above. Reproduced once; each project's own copyright line is listed
with its entry.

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

---

## Original motion library (`src/lib/motion.js`, `src/lib/motion_compose.js`)

These two files are an **original Canvas implementation written for this repository**. No keyframe
values or source code were copied from any third party. They are pure functions of normalised
progress `u` that return 2D transforms, a different technique from CSS `@keyframes` or DOM/WAAPI
animation, and they also power the 100,800-combination generative composer.

The naming conventions and general motion vocabulary (slide, zoom, roll, flip, jello, rubber band,
tada, wobble, head shake and so on) follow conventions established by other open-source motion
libraries, consulted for naming only:

- **AnimXYZ** — MIT, Copyright (c) 2019-present Ingram Projects; Miles Ingram, Mattan Ingram —
  https://github.com/ingram-projects/animxyz
- **Animate Plus** — MIT, Copyright (c) 2017-2018 Benjamin De Cock —
  https://github.com/bendc/animateplus
- **Motion (motion.dev)** — MIT, Copyright (c) 2024 Motion B.V. —
  https://github.com/motiondivision/motion

The MIT text above applies to these three as well.

## Easing functions

The easing curves in `src/lib/motion.js` (quad, cubic, quart, quint, sine, expo, circ, back,
elastic, bounce) are the standard Robert Penner easing equations, published as mathematical
formulas in the public domain, reimplemented here in normalised `f(0)=0, f(1)=1` form.

## Summary table

| File | Nature | Sources | Licence of sources |
|---|---|---|---|
| `motion.js` | Original | naming only: AnimXYZ, Animate Plus, Motion | MIT |
| `motion_compose.js` | Original | none (built on motion.js primitives) | — |
| `motion_ports.js` | **Derivative port** | Animate.css 3.7.2, Magic, Vivify, Tuesday, Woah.css | MIT (all five) |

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
