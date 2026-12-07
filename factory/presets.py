"""Preset library loading, merging and name matching."""

import copy
import difflib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PRESET_DIR = os.path.join(HERE, "presets")

_cache = {}


def load(name):
    if name in _cache:
        return _cache[name]
    path = os.path.join(PRESET_DIR, name + ".json")
    if not os.path.exists(path):
        raise FileNotFoundError("missing preset file %s" % path)
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    _cache[name] = data
    return data


def bodies():
    return load("bodies")


def props():
    return load("props")


def skies():
    return load("skies")


def cameras():
    return load("cameras")


def motions():
    return load("motions")


def merge(base, over):
    """Deep merge a model definition; part lists are appended, bones replace."""
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k in ("doc", "extends"):
            continue
        if k == "parts":
            out.setdefault("parts", [])
            out["parts"] = out["parts"] + copy.deepcopy(v)
        elif k == "extra_bones":
            out.setdefault("bones", [])
            out["bones"] = out["bones"] + copy.deepcopy(v)
        elif k == "paint" and isinstance(v, dict):
            out.setdefault("paint", {})
            for region, spec in v.items():
                out["paint"][region] = copy.deepcopy(spec)
        else:
            out[k] = copy.deepcopy(v)
    return out


def resolve_model(name):
    """Return a model definition by name from bodies then props, resolving extends."""
    for table in (bodies(), props()):
        if name in table:
            d = table[name]
            chain = []
            depth = 0
            while isinstance(d, dict) and "extends" in d:
                chain.append(d)
                parent = d["extends"]
                if parent not in table:
                    raise KeyError("preset %r extends unknown preset %r" % (name, parent))
                d = table[parent]
                depth += 1
                if depth > 8:
                    raise KeyError("preset %r has a circular extends chain" % name)
            base = copy.deepcopy(d)
            for layer in reversed(chain):
                base = merge(base, layer)
            return base
    return None


def has_model(name):
    return name in bodies() or name in props()


def closest(name, options):
    if not options:
        return None
    m = difflib.get_close_matches(str(name), list(options), n=1, cutoff=0.4)
    return m[0] if m else sorted(options)[0]


def catalogue():
    """A dict of library names used by the guide and the check output."""
    return {
        "bodies": sorted(bodies().keys()),
        "props": sorted(props().keys()),
        "skies": sorted(skies().keys()),
        "cameras": sorted(cameras().keys()),
        "motions": sorted(motions().keys()),
    }
