"""Fill defaults, repair shapes, clamp ranges, sort keys."""

import copy

from . import presets
from .schema import SCHEMA, default_for


def _round(v):
    if isinstance(v, float):
        r = round(v, 4)
        return 0.0 if r == 0 else r
    return v


def _clamp(value, lo, hi):
    return lo if value < lo else (hi if value > hi else value)


def fill_defaults(spec, value, path=""):
    if spec.get("type") == "obj":
        if value is None:
            value = {}
        if not isinstance(value, dict):
            return value
        keys = spec.get("keys")
        if keys is None:
            return dict(value)  # free-form object (motion params, sun disc)
        out = {}
        for k, sub in keys.items():
            if k in value:
                out[k] = fill_defaults(sub, value[k], path + "." + k)
            elif sub.get("default") is not None:
                out[k] = copy.deepcopy(sub["default"])
            elif sub.get("type") == "obj" and (sub.get("req") or sub.get("default") == {}):
                out[k] = fill_defaults(sub, {}, path + "." + k)
        for k, v in value.items():
            if k not in out and k not in keys:
                out[k] = v
        return out
    if spec.get("type") == "list" and isinstance(value, list):
        item = spec.get("item")
        if item and item.get("type") == "obj":
            return [fill_defaults(item, v, path + "[]") for v in value]
        return value
    return value


def normalize(data, report):
    """Return a cleaned copy of `data` and record every change in report."""
    out = fill_defaults(SCHEMA, copy.deepcopy(data), "")

    meta = out.setdefault("meta", {})
    _clamp_field(meta, "fps", report, ".meta.fps", int)
    _clamp_field(meta, "duration", report, ".meta.duration", float)
    _clamp_field(meta, "seed", report, ".meta.seed", int)
    if "orientation" not in meta or meta["orientation"] not in ("vertical", "horizontal"):
        if meta.get("orientation") not in ("vertical", "horizontal"):
            report.fix("meta.orientation", ".meta.orientation",
                       "orientation set to vertical", "ضبط الاتجاه إلى عمودي")
            meta["orientation"] = "vertical"

    # shorthands
    sky = (out.get("world") or {}).get("sky")
    if isinstance(sky, str):
        out["world"]["sky"] = {"preset": sky}
    cam = out.get("camera")
    if isinstance(cam, str):
        out["camera"] = {"preset": cam}
    world = out.setdefault("world", {})
    props = world.get("props") or []
    for i, p in enumerate(props):
        if isinstance(p, str):
            props[i] = {"preset": p}
    world["props"] = props

    anim = out.setdefault("animation", {})
    all_list = anim.get("all") or []
    for i, item in enumerate(all_list):
        if isinstance(item, str):
            all_list[i] = {"preset": item}
            report.fix("animation.string", ".animation.all[%d]" % i,
                       "preset name %r accepted for %r" % (item, item),
                       "اسم الحركة %r قُبل كما هو" % item)
    anim["all"] = all_list

    for key, val in list(anim.items()):
        if key == "all" or not isinstance(val, (dict, list)):
            continue
        preset_list = []
        channels = {}
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    preset_list.append({"preset": item})
                elif isinstance(item, dict) and item.get("preset"):
                    preset_list.append(item)
        elif isinstance(val, dict):
            if val.get("preset"):
                preset_list.append({"preset": val["preset"], "params": val.get("params") or {}})
            for item in val.get("presets") or []:
                if isinstance(item, str):
                    preset_list.append({"preset": item})
                elif isinstance(item, dict):
                    preset_list.append(item)
            src = val.get("channels")
            if isinstance(src, dict):
                channels.update(src)
            for bone, chans in val.items():
                if bone in ("preset", "params", "presets", "channels"):
                    continue
                if isinstance(chans, dict):
                    channels[bone] = chans
        for bone, chans in channels.items():
            if isinstance(chans, dict):
                for chan in ("rotation", "position"):
                    keys = chans.get(chan)
                    if isinstance(keys, list):
                        keys.sort(key=lambda k: float(k.get("t", 0)))
                        for k in keys:
                            if "v" in k:
                                k["v"] = [_round(float(x)) for x in k["v"]][:3]
        anim[key] = {"presets": preset_list, "channels": channels}

    camera = out.setdefault("camera", {})
    path = camera.get("path") or []
    path.sort(key=lambda k: float(k.get("t", 0)))
    camera["path"] = path

    shots = out.get("shots") or []
    if not shots:
        labels = ["open", "wide", "mid", "close", "final"]
        dur = float(meta.get("duration", 8))
        shots = [{"t": round(dur * (i + 0.5) / 5.0, 3), "label": labels[i]} for i in range(5)]
    out["shots"] = shots

    # round every float we know about for reproducible output
    _round_tree(out)
    return out


def _clamp_field(section, key, report, path, caster):
    if key not in section:
        return
    spec = {"fps": (12, 60), "duration": (6, 120), "seed": (0, 999999)}[key]
    try:
        v = caster(section[key])
    except (TypeError, ValueError):
        v = caster(spec[0])
    if v != section[key]:
        report.fix("coerce", path, "value converted to %s" % caster.__name__,
                   "حُوِّلت القيمة إلى %s" % ("عدد صحيح" if caster is int else "عدد"))
    if v < spec[0] or v > spec[1]:
        report.fix("clamp", path, "value %r clamped to [%s, %s]" % (v, spec[0], spec[1]),
                   "قُصَّت القيمة %r إلى [%s, %s]" % (v, spec[0], spec[1]))
        v = _clamp(v, spec[0], spec[1])
    section[key] = v


def _round_tree(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, float):
                node[k] = _round(v)
            else:
                _round_tree(v)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            if isinstance(v, float):
                node[i] = _round(v)
            else:
                _round_tree(v)
