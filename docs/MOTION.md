# vbum motion system

Two layers:

1. **`src/lib/motion.js`** — 48 authored entrances, 12 emphasis loops, 10 exits, 8 scene transitions, 30 easing curves.
2. **`src/lib/motion_compose.js`** — a composer that builds entrances out of independent layers, plus 38 more authored moves built on it.

Total authored entrances: **86**. Reachable generated entrance combinations: **100,800**.

## How the composer works

An entrance is a selection of six independent layers:

| Layer | Options | Values |
|---|---|---|
| `axis` — where it enters from | 12 | left, right, top, bottom, tl, tr, bl, br, farLeft, farRight, deep, none |
| `dynamic` — how it travels | 10 | glide, snap, settle, bounce, spring, elastic, ease, rush, soft, heavy |
| `spin` — rotation on arrival | 7 | none, tiltL, tiltR, rollL, rollR, spin, nudge |
| `scale` — size on arrival | 6 | none, grow, pop, shrink, stamp, swell |
| `skew` — shear on arrival | 5 | none, leanL, leanR, foldV, peel |
| `flutter` — wobble while moving | 4 | none, flutter, sway, jitter |

`12 × 10 × 7 × 6 × 5 × 4 = 100,800` distinct entrances, every one deterministic.

```js
const fn = MOTION.compose({ axis: 'bl', dynamic: 'settle', spin: 'tiltR', scale: 'swell' });
const tf = fn(0.6, { dist: 280 });   // -> { dx, dy, da, ds, sx, sy, alpha, skx, sky }
```

## Seeded, repeatable selection

```js
MOTION.auto(42)        // generated entrance for seed 42 (loud allowed)
MOTION.auto(42, true)  // calmer variant: never stacks three loud layers
MOTION.recipe(42)      // the recipe object
MOTION.recipeName(MOTION.recipe(42))  // "bl+settle+tiltR+swell"
MOTION.resolve('auto:c42')            // resolve a timeline reference to a function
```

No `Math.random` anywhere, so the same seed always renders the same motion and frame-by-frame
video export stays byte-stable.

## How the timeline uses it

`tools/build_timeline.py` seeds a `MotionPicker` from a CRC of the project title, then:

- alternates **authored** and **generated calm** entrances for main photos,
- gives secondary photos their own generated (louder) entrance,
- rotates 20 headline entrances and 8 label entrances,
- picks a scene transition per hard cut,
- and **refuses to reuse an entrance inside one video**.

`tools/quality_check.py` enforces that rule: a repeated photo entrance is a blocking error.

Because the seed comes from the title, two different scripts get visibly different motion design
without any manual work.

## Preview

Open `src/motion_gallery.html` in a browser. It plays every authored move on a paper card, and can
browse generated combinations 48 at a time.

## Forcing a specific move

Edit `content/timeline.json` after it is built:

```json
{ "photos": [{ "id": "port_aerial_08", "move": "castLeft" }] }
```

Or use a generated one directly: `"move": "auto:a137"`.

## Licensing

All of it is original code written for this repository. See `THIRD_PARTY_NOTICES.md`;
Animate.css was deliberately not used because v4 is under the Hippocratic License 2.1.
