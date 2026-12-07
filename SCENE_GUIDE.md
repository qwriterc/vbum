# Scene guide

`scene.json` describes one video. It is data, never code.

* Units: 1 world unit = 1 block; model parts are in Blockbench pixels (16 px = 1 block).
* Axes: +X east, +Y up, north is -Z; a character faces north unless turned.
* Unknown keys are refused, so a typo is reported instead of ignored.

## Root fields

| Field | Type | Default | Meaning |
|---|---|---|---|
| `schema_version` | str | `required` | Must be the string "1.0". |
| `meta` | obj | `required` | Identity, shape and safety level of the video. |
| `palette` | map | `{}` | Named colours (#rrggbb). Refer to them by name anywhere a colour is accepted. |
| `models` | map | `{}` | Character and prop models. Omit a model to use a preset body by name. |
| `world` | obj | `{}` | Sky, ground, fog, light and props. |
| `actors` | list | `required` | The characters in the shot. |
| `animation` | obj | `{}` | Presets under `all`, or one entry per actor name with its own `presets` and per-bone `channels`. |
| `camera` | obj | `{}` | Camera as a preset, keys, or both. |
| `shots` | list | `[]` | Times for the five preview stills. |
| `text` | obj | `None` | Optional burned-in text (ASCII only). |
| `audio` | obj | `None` | Optional soundtrack. |

### `meta`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `name` | str | `scene` | Short file name, letters and digits. |
| `orientation` | vertical / horizontal | `vertical` | vertical = 720x1280 (phone); horizontal = 1280x720 (landscape). |
| `hd` | bool | `False` | Render at 1080x1920 / 1920x1080 instead of 720x1280 / 1280x720. |
| `fps` | int | `24` | Frames per second. |
| `duration` | num | `8` | Length in seconds. Shorter than 6 is refused; longer than 30 is slow. |
| `seed` | int | `1` | Any integer. Same seed + same file = identical video. |
| `safety` | strict / normal / relaxed | `normal` | strict refuses more, relaxed auto-fixes more and only refuses on real errors. |
| `loop` | bool | `True` | Make the last frame flow into the first. |

### `models.<name>`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `bones` | list | `[]` | Skeleton. Bone names root/head/torso/arm_l/arm_r/leg_l/leg_r are used by motion presets. |
| `parts` | list | `[]` | Boxes. Every box belongs to one bone. |
| `paint` | map | `{}` | Named 16x16 paint regions. |
| `import` | str | `None` | Path to a .bbmodel inside scenes/ (optional). |

### `models.<name>.bones[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `name` | str | `required` | Bone name, unique inside the model. |
| `parent` | str | `None` | Parent bone name or null for a root bone. |
| `pivot` | vec3 | `[0, 0, 0]` | Joint position in pixels, in model space. |

### `models.<name>.parts[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `bone` | str | `required` | Bone this box follows. |
| `from` | vec3 | `required` | Box corner (lowest x, y, z) in pixels. |
| `size` | vec3 | `required` | Box size in pixels; every number must be > 0. |
| `uv` | str | `base` | Paint region name from `paint`. |

### `models.<name>.paint.<name>`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `color` | color | `#888888` | Base colour of the 16x16 region. |
| `rects` | list | `[]` | Rectangular patches inside the region. |
| `pixels` | list | `[]` | Single pixels as [x, y, colour]. |

### `models.<name>.paint.<name>.rects[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `x` | int | `0` | Left column of the patch. |
| `y` | int | `0` | Top row of the patch. |
| `w` | int | `4` | Patch width. |
| `h` | int | `4` | Patch height. |
| `color` | color | `#ffffff` | Patch colour. |

### `world`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `sky` | obj | `{}` | Sky block or a sky preset name. |
| `ground` | obj | `{}` | The floor the characters stand on. |
| `fog` | obj | `{}` | Distance haze. |
| `light` | obj | `{}` | One directional light plus ambient fill. |
| `props` | list | `[]` | Objects placed in the world. |

### `world.sky`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `preset` | str | `day_clear` | day_clear, sunset_gradient, night_stars, dawn_mist, stormy, twilight_moon. |
| `top` | color | `None` | Override the top colour. |
| `horizon` | color | `None` | Override the horizon colour. |
| `bottom` | color | `None` | Override the colour below the horizon. |
| `stars` | bool | `None` | Override star visibility. |
| `sun` | obj | `None` | Sun or moon disc: colour, size (0.01-0.2), azimuth, elevation. |

### `world.ground`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `pattern` | flat / checker / grass / dirt / sand / stone | `grass` | Floor look. |
| `color` | color | `#6a8f3a` | Main floor colour. |
| `color2` | color | `#5d7f33` | Second colour for checker and noise. |
| `tile` | num | `1.0` | Tile size in blocks. |
| `size` | num | `40` | Half-width of the floor. |

### `world.fog`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `near` | num | `18` | Distance where fog starts. |
| `far` | num | `60` | Distance where fog is full. |
| `color` | color | `None` | Fog colour; defaults to the horizon colour. |

### `world.light`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `azimuth` | num | `135` | Direction the light comes from, degrees clockwise from north. |
| `elevation` | num | `55` | Height of the light above the horizon. |
| `ambient` | num | `0.4` | Fill light so shadowed faces stay readable. |
| `strength` | num | `0.95` | How strong the direct light is. |

### `world.props[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `preset` | str | `None` | A prop from the library, e.g. tree_oak, house_small, bridge. |
| `model` | str | `None` | A model declared in `models`. |
| `at` | vec3 | `[0, 0, 0]` | Position in blocks. y=0 sits on the floor. |
| `rotate` | vec3 | `[0, 0, 0]` | Rotation in degrees. |
| `scale` | num | `1.0` | Uniform scale. |
| `collide` | bool | `True` | Characters may not walk through it. |

### `actors[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `model` | str | `humanoid_basic` | Model name from `models`, or a body preset name. |
| `name` | str | `None` | Optional handle used by `animation` and the camera target. |
| `at` | vec3 | `[0, 0, 0]` | Feet position in blocks. y=0 stands on the floor. |
| `facing` | north / south / east / west | `north` | Which way the character looks. |
| `scale` | num | `1.0` | Body size multiplier. |
| `shadow` | bool | `True` | Draw a soft shadow under the feet. |
| `role` | primary / secondary | `primary` | The primary actor is framed by the camera and may not be blocked. |

### `animation`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `all` | list | `[]` | Presets applied to every actor. |

### `animation.all[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `preset` | str | `required` | Motion preset name. |
| `params` | obj | `{}` | Preset parameters, e.g. {"speed": 1.2, "amp": 10}. |
| `at` | num | `-` | Beat: start this preset at this second instead of the whole clip. |
| `length` | num | `1.0` | Beat length in seconds when 'at' is set. |

### `animation.<actor name>`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `presets` | list | `[]` | Presets applied to this actor. |
| `channels` | map | `{}` | Keyed channels per bone name. |

### `animation.<actor name>.presets[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `preset` | str | `required` | Motion preset name. |
| `params` | obj | `{}` | Preset parameters. |
| `at` | num | `-` | Beat: start this preset at this second instead of the whole clip. |
| `length` | num | `1.0` | Beat length in seconds when 'at' is set. |

### `animation.<actor name>.channels.<name>`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `rotation` | list | `[]` | Rotation keyframes for this bone. |
| `position` | list | `[]` | Position keyframes for this bone. |

### `animation.<actor name>.channels.<name>.rotation[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `t` | num | `required` | Time in seconds. |
| `v` | vec3 | `required` | Euler angles in degrees. |
| `ease` | linear / smoothstep / ease_in / ease_out | `smoothstep` | Interpolation into this key. |

### `animation.<actor name>.channels.<name>.position[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `t` | num | `required` | Time in seconds. |
| `v` | vec3 | `required` | Offset in pixels. |
| `ease` | linear / smoothstep / ease_in / ease_out | `smoothstep` | Interpolation into this key. |

### `camera`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `preset` | str | `None` | establishing_dolly, orbit_slow, push_in, tracking_follow, close_up, over_shoulder, crane_up, parallax_pan. |
| `fov` | num | `45` | Vertical field of view in degrees. |
| `target` | str | `None` | Actor name to frame, or null for the average of all actors. |
| `path` | list | `[]` | Explicit camera path. Presets fill this when omitted. |

### `camera.path[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `t` | num | `required` | Time in seconds. |
| `pos` | vec3 | `required` | Eye position in blocks. |
| `target` | vec3 | `None` | Look-at point; defaults to the framed actor. |
| `fov` | num | `None` | Override the field of view here. |
| `ease` | linear / smoothstep / ease_in / ease_out | `smoothstep` | Interpolation into this key. |

### `shots[]`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `t` | num | `required` | Time in seconds. |
| `label` | str | `` | Name used in preview filenames. |

### `text`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `title` | str | `None` | Large line at the top. |
| `subtitle` | str | `None` | Small line under the title. |
| `banner` | str | `None` | Line at the bottom. |
| `color` | color | `#ffffff` | Text colour. |
| `shadow` | bool | `True` | Draw a dark offset behind the text. |

### `audio`

| Field | Type | Default | Meaning |
|---|---|---|---|
| `file` | str | `required` | Path to an audio file inside scenes/. |
| `level` | num | `0.8` | Volume. |
| `start` | num | `0` | Seconds to skip in the audio file. |

## Library

* **bodies** (6): child, elder, humanoid_basic, knight, mage, villager
* **props** (13): bridge, fence, house_small, house_two_story, lamp_post, market_stall, pine, rock, signpost, tree_oak, tree_small, wall, well
* **skies** (6): dawn_mist, day_clear, night_stars, stormy, sunset_gradient, twilight_moon
* **cameras** (8): close_up, crane_up, establishing_dolly, orbit_slow, over_shoulder, parallax_pan, push_in, tracking_follow
* **motions** (11): celebrate, idle_breath, jump, look_around, run_cycle, sit, spin, swing, talk_gesture, walk_cycle, wave

