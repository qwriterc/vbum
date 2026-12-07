"""The single source of truth for the scene format.

Everything the writer may put in scene.json is declared here: type, range,
default and one English line of documentation. The guide, the writer prompt
and the operator prompt are generated from this file, and the validator walks
it, so the documentation cannot drift from the code.
"""

from . import SCHEMA_VERSION

SCHEMA = {
    "type": "obj",
    "name": "vbum scene",
    "version": SCHEMA_VERSION,
    "units": "1 world unit = 1 block; model parts are in Blockbench pixels (16 px = 1 block)",
    "axes": "+X east, +Y up, north is -Z; a character faces north unless turned",
    "keys": {
        "schema_version": {"type": "str", "req": True, "doc": "Must be the string \"1.0\"."},
        "meta": {"type": "obj", "req": True, "doc": "Identity, shape and safety level of the video.", "keys": {
            "name": {"type": "str", "default": "scene", "doc": "Short file name, letters and digits."},
            "orientation": {"type": "enum", "values": ["vertical", "horizontal"], "default": "vertical",
                            "doc": "vertical = 720x1280 (phone); horizontal = 1280x720 (landscape)."},
            "hd": {"type": "bool", "default": False, "doc": "Render at 1080x1920 / 1920x1080 instead of 720x1280 / 1280x720."},
            "fps": {"type": "int", "default": 24, "range": [12, 60], "doc": "Frames per second."},
            "duration": {"type": "num", "default": 8, "range": [6, 120],
                         "doc": "Length in seconds. Shorter than 6 is refused; longer than 30 is slow."},
            "seed": {"type": "int", "default": 1, "range": [0, 999999],
                     "doc": "Any integer. Same seed + same file = identical video."},
            "safety": {"type": "enum", "values": ["strict", "normal", "relaxed"], "default": "normal",
                       "doc": "strict refuses more, relaxed auto-fixes more and only refuses on real errors."},
            "loop": {"type": "bool", "default": True, "doc": "Make the last frame flow into the first."},
        }},
        "palette": {"type": "map", "of": "color", "default": {},
                    "doc": "Named colours (#rrggbb). Refer to them by name anywhere a colour is accepted."},
        "models": {"type": "map", "of": {"type": "obj", "keys": {
            "bones": {"type": "list", "item": {"type": "obj", "keys": {
                "name": {"type": "str", "req": True, "doc": "Bone name, unique inside the model."},
                "parent": {"type": "str", "default": None, "doc": "Parent bone name or null for a root bone."},
                "pivot": {"type": "vec3", "default": [0, 0, 0], "doc": "Joint position in pixels, in model space."},
            }}, "default": [], "doc": "Skeleton. Bone names root/head/torso/arm_l/arm_r/leg_l/leg_r are used by motion presets."},
            "parts": {"type": "list", "item": {"type": "obj", "keys": {
                "bone": {"type": "str", "req": True, "doc": "Bone this box follows."},
                "from": {"type": "vec3", "req": True, "doc": "Box corner (lowest x, y, z) in pixels."},
                "size": {"type": "vec3", "req": True, "doc": "Box size in pixels; every number must be > 0."},
                "uv": {"type": "str", "default": "base", "doc": "Paint region name from `paint`."},
            }}, "default": [], "doc": "Boxes. Every box belongs to one bone."},
            "paint": {"type": "map", "of": {"type": "obj", "keys": {
                "color": {"type": "color", "default": "#888888", "doc": "Base colour of the 16x16 region."},
                "rects": {"type": "list", "item": {"type": "obj", "keys": {
                    "x": {"type": "int", "default": 0, "range": [0, 15], "doc": "Left column of the patch."},
                    "y": {"type": "int", "default": 0, "range": [0, 15], "doc": "Top row of the patch."},
                    "w": {"type": "int", "default": 4, "range": [1, 16], "doc": "Patch width."},
                    "h": {"type": "int", "default": 4, "range": [1, 16], "doc": "Patch height."},
                    "color": {"type": "color", "default": "#ffffff", "doc": "Patch colour."},
                }}, "default": [], "doc": "Rectangular patches inside the region."},
                "pixels": {"type": "list", "item": {"type": "vec3", "default": [0, 0, 0]}, "default": [],
                           "doc": "Single pixels as [x, y, colour]."},
            }}, "default": {}, "doc": "Named 16x16 paint regions."},
            "import": {"type": "str", "default": None, "doc": "Path to a .bbmodel inside scenes/ (optional)."},
        }}, "default": {}, "doc": "Character and prop models. Omit a model to use a preset body by name."},
        "world": {"type": "obj", "default": {}, "doc": "Sky, ground, fog, light and props.", "keys": {
            "sky": {"type": "obj", "default": {}, "doc": "Sky block or a sky preset name.", "keys": {
                "preset": {"type": "str", "default": "day_clear", "doc": "day_clear, sunset_gradient, night_stars, dawn_mist, stormy, twilight_moon."},
                "top": {"type": "color", "default": None, "doc": "Override the top colour."},
                "horizon": {"type": "color", "default": None, "doc": "Override the horizon colour."},
                "bottom": {"type": "color", "default": None, "doc": "Override the colour below the horizon."},
                "stars": {"type": "bool", "default": None, "doc": "Override star visibility."},
                "sun": {"type": "obj", "default": None, "doc": "Sun or moon disc: colour, size (0.01-0.2), azimuth, elevation."},
            }},
            "ground": {"type": "obj", "default": {}, "doc": "The floor the characters stand on.", "keys": {
                "pattern": {"type": "enum", "values": ["flat", "checker", "grass", "dirt", "sand", "stone"], "default": "grass",
                            "doc": "Floor look."},
                "color": {"type": "color", "default": "#6a8f3a", "doc": "Main floor colour."},
                "color2": {"type": "color", "default": "#5d7f33", "doc": "Second colour for checker and noise."},
                "tile": {"type": "num", "default": 1.0, "range": [0.25, 8], "doc": "Tile size in blocks."},
                "size": {"type": "num", "default": 40, "range": [8, 200], "doc": "Half-width of the floor."},
            }},
            "fog": {"type": "obj", "default": {}, "doc": "Distance haze.", "keys": {
                "near": {"type": "num", "default": 18, "range": [0, 200], "doc": "Distance where fog starts."},
                "far": {"type": "num", "default": 60, "range": [1, 400], "doc": "Distance where fog is full."},
                "color": {"type": "color", "default": None, "doc": "Fog colour; defaults to the horizon colour."},
            }},
            "light": {"type": "obj", "default": {}, "doc": "One directional light plus ambient fill.", "keys": {
                "azimuth": {"type": "num", "default": 135, "range": [0, 360], "doc": "Direction the light comes from, degrees clockwise from north."},
                "elevation": {"type": "num", "default": 55, "range": [5, 90], "doc": "Height of the light above the horizon."},
                "ambient": {"type": "num", "default": 0.40, "range": [0.05, 1], "doc": "Fill light so shadowed faces stay readable."},
                "strength": {"type": "num", "default": 0.95, "range": [0, 2], "doc": "How strong the direct light is."},
            }},
            "props": {"type": "list", "item": {"type": "obj", "keys": {
                "preset": {"type": "str", "default": None, "doc": "A prop from the library, e.g. tree_oak, house_small, bridge."},
                "model": {"type": "str", "default": None, "doc": "A model declared in `models`."},
                "at": {"type": "vec3", "default": [0, 0, 0], "doc": "Position in blocks. y=0 sits on the floor."},
                "rotate": {"type": "vec3", "default": [0, 0, 0], "doc": "Rotation in degrees."},
                "scale": {"type": "num", "default": 1.0, "range": [0.1, 20], "doc": "Uniform scale."},
                "collide": {"type": "bool", "default": True, "doc": "Characters may not walk through it."},
            }}, "default": [], "doc": "Objects placed in the world."},
        }},
        "actors": {"type": "list", "req": True, "doc": "The characters in the shot.", "item": {"type": "obj", "keys": {
            "model": {"type": "str", "default": "humanoid_basic", "doc": "Model name from `models`, or a body preset name."},
            "name": {"type": "str", "default": None, "doc": "Optional handle used by `animation` and the camera target."},
            "at": {"type": "vec3", "default": [0, 0, 0], "doc": "Feet position in blocks. y=0 stands on the floor."},
            "facing": {"type": "enum", "values": ["north", "south", "east", "west"], "default": "north",
                       "doc": "Which way the character looks."},
            "scale": {"type": "num", "default": 1.0, "range": [0.3, 6], "doc": "Body size multiplier."},
            "shadow": {"type": "bool", "default": True, "doc": "Draw a soft shadow under the feet."},
            "role": {"type": "enum", "values": ["primary", "secondary"], "default": "primary",
                     "doc": "The primary actor is framed by the camera and may not be blocked."},
        }}},
        "animation": {"type": "obj", "default": {}, "doc": "Presets under `all`, or one entry per actor name with its own `presets` and per-bone `channels`.", "keys": {
            "all": {"type": "list", "item": {"type": "obj", "keys": {
                "preset": {"type": "str", "req": True, "doc": "Motion preset name."},
                "params": {"type": "obj", "default": {}, "doc": "Preset parameters, e.g. {\"speed\": 1.2, \"amp\": 10}."},
                "at": {"type": "num", "doc": "Beat: start this preset at this second instead of the whole clip."},
                "length": {"type": "num", "default": 1.0, "range": [0.05, 120], "doc": "Beat length in seconds when 'at' is set."},
            }}, "default": [], "doc": "Presets applied to every actor."},
        }, "extra": {"type": "obj", "doc": "One entry per actor name: presets and per-bone channels for that actor only.",
                     "keys": {
                         "presets": {"type": "list", "item": {"type": "obj", "keys": {
                             "preset": {"type": "str", "req": True, "doc": "Motion preset name."},
                             "params": {"type": "obj", "default": {}, "doc": "Preset parameters."},
                             "at": {"type": "num", "doc": "Beat: start this preset at this second instead of the whole clip."},
                             "length": {"type": "num", "default": 1.0, "range": [0.05, 120], "doc": "Beat length in seconds when 'at' is set."},
                         }}, "default": [], "doc": "Presets applied to this actor."},
                         "channels": {"type": "map", "default": {},
                                      "of": {"type": "obj", "keys": {
                                          "rotation": {"type": "list", "item": {"type": "obj", "keys": {
                                              "t": {"type": "num", "req": True, "doc": "Time in seconds."},
                                              "v": {"type": "vec3", "req": True, "doc": "Euler angles in degrees."},
                                              "ease": {"type": "enum", "values": ["linear", "smoothstep", "ease_in", "ease_out"], "default": "smoothstep",
                                                       "doc": "Interpolation into this key."},
                                          }}, "default": [], "doc": "Rotation keyframes for this bone."},
                                          "position": {"type": "list", "item": {"type": "obj", "keys": {
                                              "t": {"type": "num", "req": True, "doc": "Time in seconds."},
                                              "v": {"type": "vec3", "req": True, "doc": "Offset in pixels."},
                                              "ease": {"type": "enum", "values": ["linear", "smoothstep", "ease_in", "ease_out"], "default": "smoothstep",
                                                       "doc": "Interpolation into this key."},
                                          }}, "default": [], "doc": "Position keyframes for this bone."},
                                      }},
                                      "doc": "Keyed channels per bone name."},
                     }}},
        "camera": {"type": "obj", "default": {}, "doc": "Camera as a preset, keys, or both.", "keys": {
            "preset": {"type": "str", "default": None, "doc": "establishing_dolly, orbit_slow, push_in, tracking_follow, close_up, over_shoulder, crane_up, parallax_pan."},
            "fov": {"type": "num", "default": 45, "range": [15, 90], "doc": "Vertical field of view in degrees."},
            "target": {"type": "str", "default": None, "doc": "Actor name to frame, or null for the average of all actors."},
            "path": {"type": "list", "item": {"type": "obj", "keys": {
                "t": {"type": "num", "req": True, "doc": "Time in seconds."},
                "pos": {"type": "vec3", "req": True, "doc": "Eye position in blocks."},
                "target": {"type": "vec3", "default": None, "doc": "Look-at point; defaults to the framed actor."},
                "fov": {"type": "num", "default": None, "doc": "Override the field of view here."},
                "ease": {"type": "enum", "values": ["linear", "smoothstep", "ease_in", "ease_out"], "default": "smoothstep",
                         "doc": "Interpolation into this key."},
            }}, "default": [], "doc": "Explicit camera path. Presets fill this when omitted."},
        }},
        "shots": {"type": "list", "item": {"type": "obj", "keys": {
            "t": {"type": "num", "req": True, "doc": "Time in seconds."},
            "label": {"type": "str", "default": "", "doc": "Name used in preview filenames."},
        }}, "default": [], "doc": "Times for the five preview stills."},
        "text": {"type": "obj", "default": None, "doc": "Optional burned-in text (ASCII only).", "keys": {
            "title": {"type": "str", "default": None, "doc": "Large line at the top."},
            "subtitle": {"type": "str", "default": None, "doc": "Small line under the title."},
            "banner": {"type": "str", "default": None, "doc": "Line at the bottom."},
            "color": {"type": "color", "default": "#ffffff", "doc": "Text colour."},
            "shadow": {"type": "bool", "default": True, "doc": "Draw a dark offset behind the text."},
        }},
        "audio": {"type": "obj", "default": None, "doc": "Optional soundtrack.", "keys": {
            "file": {"type": "str", "req": True, "doc": "Path to an audio file inside scenes/."},
            "level": {"type": "num", "default": 0.8, "range": [0, 1], "doc": "Volume."},
            "start": {"type": "num", "default": 0, "range": [0, 600], "doc": "Seconds to skip in the audio file."},
        }},
    },
}

ENUMS = {}
def _collect(spec, path=""):
    for k, d in spec.get("keys", {}).items():
        p = path + "." + k if path else k
        if d.get("type") == "enum":
            ENUMS[p] = d["values"]
        for sub in ("keys", "item", "of"):
            child = d.get(sub)
            if isinstance(child, dict) and "keys" in child:
                _collect(child, p + "[]" if sub == "item" else p)

_collect(SCHEMA)


def default_for(field):
    t = field.get("type")
    if "default" in field:
        return field["default"]
    if t == "obj":
        return {}
    if t == "list":
        return []
    if t == "map":
        return {}
    if t == "str":
        return ""
    if t == "int":
        return 0
    if t == "num":
        return 0.0
    if t == "bool":
        return False
    if t == "vec3":
        return [0, 0, 0]
    if t == "color":
        return "#ffffff"
    return None


def docs_markdown():
    """Generate SCENE_GUIDE.md from the schema."""
    lines = ["# Scene guide",
             "",
             "`scene.json` describes one video. It is data, never code.",
             "",
             "* Units: " + SCHEMA["units"] + ".",
             "* Axes: " + SCHEMA["axes"] + ".",
             "* Unknown keys are refused, so a typo is reported instead of ignored.",
             ""]

    def table(spec, title):
        lines.append(title)
        lines.append("")
        lines.append("| Field | Type | Default | Meaning |")
        lines.append("|---|---|---|---|")
        for k, d in spec["keys"].items():
            t = d.get("type", "?")
            if t == "enum":
                t = " / ".join(d["values"])
            dflt = d.get("default", "-")
            if d.get("req"):
                dflt = "required"
            lines.append("| `%s` | %s | `%s` | %s |" % (k, t, dflt, d.get("doc", "")))
        lines.append("")

    def walk(spec, path, depth):
        table(spec, "## Root fields" if depth == 0 else "### `%s`" % path)
        for k, d in spec["keys"].items():
            child = path + "." + k if path else k
            if "keys" in d:
                walk(d, child, depth + 1)
                extra = d.get("extra")
                if isinstance(extra, dict) and "keys" in extra:
                    walk(extra, child + ".<actor name>", depth + 1)
            elif d.get("type") == "list" and isinstance(d.get("item"), dict) and "keys" in d["item"]:
                walk(d["item"], child + "[]", depth + 1)
            elif d.get("type") == "map" and isinstance(d.get("of"), dict) and "keys" in d["of"]:
                walk(d["of"], child + ".<name>", depth + 1)

    walk(SCHEMA, "", 0)

    try:
        from . import presets
        lines += ["## Library", ""]
        for group, names in presets.catalogue().items():
            lines.append("* **%s** (%d): %s" % (group, len(names), ", ".join(names)))
        lines.append("")
    except Exception:
        pass
    return "\n".join(lines) + "\n"
