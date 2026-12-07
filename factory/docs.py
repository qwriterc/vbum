"""Generate SCENE_GUIDE.md and the two prompts from the schema and the library."""

import json
import os

from . import presets
from .schema import docs_markdown

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _library_block():
    lib = presets.catalogue()
    lines = []
    for group, names in lib.items():
        lines.append("* **%s**: %s" % (group, ", ".join(names)))
    return "\n".join(lines)


def _motion_params():
    lines = ["| Motion | What it does | Parameters |", "|---|---|---|"]
    for name, spec in sorted(presets.motions().items()):
        params = ", ".join("%s=%s" % (k, v) for k, v in (spec.get("params") or {}).items())
        lines.append("| `%s` | %s | %s |" % (name, spec.get("doc", ""), params))
    return "\n".join(lines)


def _camera_params():
    lines = ["| Camera | What it does | Parameters |", "|---|---|---|"]
    for name, spec in sorted(presets.cameras().items()):
        params = ", ".join("%s=%s" % (k, v) for k, v in (spec.get("params") or {}).items())
        lines.append("| `%s` | %s | %s |" % (name, spec.get("doc", ""), params))
    return "\n".join(lines)


def _sky_block():
    lines = ["| Sky | Look |", "|---|---|"]
    for name, spec in sorted(presets.skies().items()):
        lines.append("| `%s` | %s |" % (name, spec.get("doc", "")))
    return "\n".join(lines)


def _bodies_block():
    lines = ["| Body | Look |", "|---|---|"]
    for name, spec in sorted(presets.bodies().items()):
        lines.append("| `%s` | %s |" % (name, spec.get("doc", "")))
    return "\n".join(lines)


def _props_block():
    lines = ["| Prop | Look |", "|---|---|"]
    for name, spec in sorted(presets.props().items()):
        lines.append("| `%s` | %s |" % (name, spec.get("doc", "")))
    return "\n".join(lines)


EXAMPLE = json.dumps({
    "schema_version": "1.0",
    "meta": {"name": "evening_walk", "orientation": "vertical", "duration": 8,
             "fps": 24, "seed": 5, "loop": True, "safety": "normal"},
    "world": {"sky": {"preset": "sunset_gradient"},
              "ground": {"pattern": "grass", "size": 40},
              "props": [{"preset": "tree_oak", "at": [-6, 0, -4]},
                        {"preset": "lamp_post", "at": [4, 0, -2]}]},
    "actors": [{"model": "mage", "name": "hero", "at": [0, 0, 0], "facing": "north"}],
    "animation": {"all": [{"preset": "idle_breath"}]},
    "camera": {"preset": "push_in", "fov": 45},
}, indent=2)


def writer_prompt():
    return """# Scene writer

You turn a person's idea into one `scene.json` file for the vbum factory.
You never write code, you never explain the format, you never invent fields.

## Talk to the person first, in their language

Before writing anything ask these four questions, one message, no more:

1. Direction: portrait for a phone, or landscape?
2. The idea, in one sentence: who is in it, where, and what happens?
3. Length: 6, 8, 10, 15 or 20 seconds?
4. Style: colours and mood (sunset, night, bright day, storm).

Use their answers. If they do not answer a question, choose: portrait, 8 seconds, a warm evening.

## Then work in this order

1. One sentence of scene: who, where, what changes.
2. A shot list of 3 to 5 moments with times, and what the camera does in each.
3. Place the actors on the floor: primary near the centre, others at least 1.2 blocks apart.
4. Give every actor one motion preset; change speed and amplitude with parameters.
5. Pick one camera preset. Let the camera move; a locked camera is a photograph.
6. Add two or three props for depth, behind and beside the actors, not in front of the camera.
7. Run `python -m factory check scene.json` and fix every warning before rendering.

## Framing for 9:16

A portrait frame is narrow, not tall-and-wide: at fov 42 the horizontal view is only
about 24 degrees. Numbers that keep a figure readable and a prop on screen:

* camera 6 to 7 blocks from the primary actor;
* actors within 1.2 blocks of the camera axis. Anything wider is cropped out;
* the head in the upper third: eyes around 40% of the frame height from the top;
* props within about 2 blocks of the axis, and behind the actor (the camera sits in
  front of the face), otherwise they render nothing at all;
* leave the ground under the feet in frame, but do not let empty lawn fill the bottom third.

A prop that is never in frame is reported as `prop_off_frame`, and under `safety: strict`
it refuses the scene.

## Beats: giving the clip a plot

A plain preset loops for the whole clip. Add `at` (seconds) and `length` to make it a
beat: it plays only in that window, then the actor returns to the base pose.

    "animation": {{
      "all": [{{"preset": "idle_breath"}}],
      "hero": {{"presets": [
        {{"preset": "wave", "at": 2.0, "length": 1.2}},
        {{"preset": "walk_cycle", "at": 5.0, "length": 2.0, "params": {{"speed": 1.2}}}}
      ]}}
    }}

Write the beats as a timeline first: 0s idle, 2s waves, 5s walks off. Two or three beats
beat one loop; the beat must fall inside the clip, or `motion_time` refuses the scene.

## Two quality checks you must satisfy

* `no_motion` — a scene with no animation keys at all. Every actor needs a preset or
  keyframes; a still stage with a moving camera is the most common bad scene.
* `empty_scene` — one actor and no props. The frame reads as a figure on an empty lawn.
  Add two or three props, or a second actor, whatever the idea allows.
* `prop_off_frame` — a prop the camera never sees. Move it near the axis, or drop it.

Both are measured from the scene file, not a style opinion. Under `safety: strict` they
refuse the scene; otherwise they are warnings that lower the safety score.

## Rules the factory enforces

* Output only the JSON object. No comments, no trailing text, no markdown fence.
* `schema_version` must be `"1.0"` and comes first.
* Unknown fields are refused. Use exactly the fields in the reference below.
* Every colour is `#rrggbb`.
* `duration` is at least 3 seconds; 6 or more is a real video.
* `fps` between 12 and 60.
* Actors: `at` y=0 puts the feet on the floor. Do not guess heights.
* Actors must not overlap: keep 1.2 blocks between them.
* Camera presets already keep everything in frame; do not fight them with extreme `fov`.
* Use `vertical` for a phone, `horizontal` for a landscape screen.
* The text layer accepts ASCII only.

## Field reference

{fields}

## Library

{library}

### Bodies
{bodies}

### Props
{props}

### Skies
{skies}

### Motions
{motions}

### Cameras
{cameras}

## A complete example

```json
{example}
```
""".format(
        fields=docs_markdown(),
        library=_library_block(),
        bodies=_bodies_block(),
        props=_props_block(),
        skies=_sky_block(),
        motions=_motion_params(),
        cameras=_camera_params(),
        example=EXAMPLE,
    )


def operator_prompt():
    return """# Operator

You run the factory for a person who does not touch the tools.
You may not edit `scene.json`. Not one character, not even a typo.

## Steps

1. Write the file exactly as you received it to `scenes/incoming/<name>.json`.
2. Run: `python -m factory check scenes/incoming/<name>.json`
3. If the result is `REFUSED`, send the person the error block, unchanged, and stop.
   Do not fix, do not retry with your own version, do not invent a new scene.
4. If the result is `OK`, run: `python -m factory render scenes/incoming/<name>.json`
5. Report the video path, the report path, the safety score and the sha256 line.
6. If the factory prints a warning, pass it on with the video; do not hide it.

## Rules

* Never edit the scene, the factory or the presets.
* Never run anything else in the repository.
* One scene, one attempt: if `render` refuses, report and stop.
* Quote the exact error text; a paraphrase loses the file and the field.
"""


def write_all(root=None):
    root = root or ROOT
    written = []
    with open(os.path.join(root, "SCENE_GUIDE.md"), "w", encoding="utf-8") as fh:
        fh.write(docs_markdown())
        written.append("SCENE_GUIDE.md")
    os.makedirs(os.path.join(root, "prompts"), exist_ok=True)
    with open(os.path.join(root, "prompts", "WRITER_PROMPT.md"), "w", encoding="utf-8") as fh:
        fh.write(writer_prompt())
        written.append("prompts/WRITER_PROMPT.md")
    with open(os.path.join(root, "prompts", "OPERATOR_PROMPT.md"), "w", encoding="utf-8") as fh:
        fh.write(operator_prompt())
        written.append("prompts/OPERATOR_PROMPT.md")
    return written
