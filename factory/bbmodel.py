"""Export a model as a Blockbench .bbmodel (best effort, schema 4.x)."""

import json
import math
import uuid

MODEL_FORMAT = "free"


def _uid(seed):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "vbum:" + seed))


def export(model, data, path):
    bones = []
    for i, name in enumerate(model.bone_names):
        parent = model.bone_parent[i]
        bones.append({
            "name": name,
            "origin": list(model.bone_pivot[i]),
            "parent": model.bone_names[parent] if parent is not None else None,
            "uuid": _uid(model.name + ":bone:" + name),
        })
    elements = []
    for idx, part in enumerate(model.parts):
        x0 = min(c[0] for c in part.corners)
        y0 = min(c[1] for c in part.corners)
        z0 = min(c[2] for c in part.corners)
        x1 = max(c[0] for c in part.corners)
        y1 = max(c[1] for c in part.corners)
        z1 = max(c[2] for c in part.corners)
        faces = {}
        for face in part.faces:
            i0, i1, i2, i3, u0, v0, u1, v1, nx, ny, nz = face
            direction = _face_name((nx, ny, nz))
            size = model.atlas.size
            faces[direction] = {
                "uv": [u0 * size, v0 * size, u1 * size, v1 * size],
                "texture": 0,
            }
        elements.append({
            "name": model.bone_names[part.bone],
            "from": [round(x0, 4), round(y0, 4), round(z0, 4)],
            "to": [round(x1, 4), round(y1, 4), round(z1, 4)],
            "origin": list(model.bone_pivot[part.bone]),
            "uuid": _uid("%s:part:%d" % (model.name, idx)),
            "faces": faces,
            "type": "cube",
        })
    animations = _animations(model, data)
    doc = {
        "meta": {
            "format_version": "4.10",
            "model_format": MODEL_FORMAT,
            "box_uv": False,
        },
        "name": model.name,
        "resolution": {"width": model.atlas.size, "height": model.atlas.size},
        "elements": elements,
        "outliner": bones,
        "textures": [{
            "name": model.name + "_atlas.png",
            "uuid": _uid(model.name + ":tex"),
            "source": "",
        }],
        "animations": animations,
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
    return path


def _face_name(n):
    return {(0, 0, -1): "north", (0, 0, 1): "south", (-1, 0, 0): "west",
            (1, 0, 0): "east", (0, 1, 0): "up", (0, -1, 0): "down"}.get(n, "north")


def _animations(model, data):
    anim = data.get("animation") or {}
    channels = {}
    for key, val in anim.items():
        if key == "all" or not isinstance(val, dict):
            continue
        for bone, chans in (val.get("channels") or {}).items():
            if not isinstance(chans, dict):
                continue
            channels.setdefault(bone, {})
            for chan in ("rotation", "position"):
                if chans.get(chan):
                    channels[bone][chan] = chans[chan]
    if not channels:
        return []
    animators = {}
    for bone, chans in channels.items():
        keys = []
        for chan, factor in (("rotation", 1.0), ("position", 1.0)):
            for k in chans.get(chan) or []:
                t = float(k.get("t", 0))
                v = k.get("v") or [0, 0, 0]
                entry = {"time": t}
                if chan == "rotation":
                    entry["rotation"] = list(v)
                else:
                    entry["position"] = list(v)
                keys.append((t, chan, entry))
        keys.sort(key=lambda x: (x[0], x[1]))
        animators[bone] = {
            "name": bone,
            "type": "bone",
            "keyframes": [{"channel": c, "time": t, "data_points": [
                {"x": v[0], "y": v[1], "z": v[2]} if c == "rotation" else
                {"x": v[0], "y": v[1], "z": v[2]} for v in [k.get("v") or [0, 0, 0]]
            ]} for t, c, k in [(e["time"], c, e) for t, c, e in keys]],
        }
    return [{
        "name": "vbum_scene",
        "uuid": _uid(model.name + ":anim"),
        "loop": "loop",
        "animators": animators,
    }]
