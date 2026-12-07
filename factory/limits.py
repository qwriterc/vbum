"""Caps on scene size and a render time estimate shown by `check`."""

MAX_MODELS = 40
MAX_PARTS = 500
MAX_ACTORS = 20
MAX_PROPS = 600
MAX_KEYS = 3000
MAX_FRAMES = 1440


def animation_keys(data):
    """Everything that can move an actor: presets, the "all" list and channels."""
    anim = data.get("animation") or {}
    total = len(anim.get("all") or [])
    for k, v in anim.items():
        if k == "all" or not isinstance(v, dict):
            continue
        total += len(v.get("presets") or [])
        for bone, chans in (v.get("channels") or {}).items():
            if isinstance(chans, dict):
                for chan in ("rotation", "position"):
                    total += len(chans.get(chan) or [])
    return total


def counts(data):
    models = data.get("models") or {}
    parts = 0
    for m in models.values():
        parts += len((m or {}).get("parts") or [])
    keys = animation_keys(data)
    return {
        "models": len(models),
        "parts": parts,
        "actors": len(data.get("actors") or []),
        "props": len((data.get("world") or {}).get("props") or []),
        "keys": keys,
    }


def check(data, report):
    c = counts(data)
    limits = (("models", MAX_MODELS), ("parts", MAX_PARTS), ("actors", MAX_ACTORS),
              ("props", MAX_PROPS), ("keys", MAX_KEYS))
    for name, cap in limits:
        if c[name] > cap:
            report.error("limit", "." + name,
                         "%s = %d exceeds the limit of %d" % (name, c[name], cap),
                         "%s تجاوز الحد المسموح %d" % (name, cap))
    meta = data.get("meta") or {}
    frames = int(round(float(meta.get("duration", 8)) * int(meta.get("fps", 24))))
    if frames > MAX_FRAMES:
        report.error("limit", ".meta.duration",
                     "%d frames exceed the limit of %d" % (frames, MAX_FRAMES),
                     "عدد الإطارات %d تجاوز الحد %d" % (frames, MAX_FRAMES))
    return c, frames


def estimate(data):
    """Rough render seconds, calibrated on the software renderer."""
    meta = data.get("meta") or {}
    vertical = meta.get("orientation", "vertical") == "vertical"
    w, h = (720, 1280) if vertical else (1280, 720)
    if meta.get("hd"):
        w, h = (1080, 1920) if vertical else (1920, 1080)
    frames = int(round(float(meta.get("duration", 8)) * int(meta.get("fps", 24))))
    c = counts(data)
    parts = c["parts"] + 6 * c["actors"] + 6 * c["props"]
    mp = (w * h) / 921600.0
    per_frame = 0.36 * mp + 0.0022 * parts * mp * 0.5 + 0.00002 * c["props"] * mp
    return {
        "frames": frames,
        "size": "%dx%d" % (w, h),
        "seconds": round(frames * per_frame, 1),
        "minutes": round(frames * per_frame / 60.0, 2),
    }
