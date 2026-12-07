"""Camera paths: presets, explicit keys, framing and collision avoidance."""

import math

from . import mathutil as mu
from . import presets


class CameraPath:
    def __init__(self, keys, fov):
        self.keys = keys
        self.fov = fov

    def sample(self, t):
        keys = self.keys
        if not keys:
            return ((0.0, 3.0, 6.0), (0.0, 1.0, 0.0), self.fov)
        if len(keys) == 1 or t <= keys[0]["t"]:
            k = keys[0]
            return (k["eye"], k["target"], k.get("fov", self.fov))
        for i in range(1, len(keys)):
            k0 = keys[i - 1]
            k1 = keys[i]
            if t <= k1["t"] or i == len(keys) - 1:
                span = k1["t"] - k0["t"]
                u = 0.0 if span <= 1e-9 else (t - k0["t"]) / span
                u = mu.ease(k1.get("ease", "smoothstep"), u)
                eye = mu.lerp(k0["eye"], k1["eye"], u)
                tgt = mu.lerp(k0["target"], k1["target"], u)
                fov = k0.get("fov", self.fov) + (k1.get("fov", self.fov) - k0.get("fov", self.fov)) * u
                return (eye, tgt, fov)
        k = keys[-1]
        return (k["eye"], k["target"], k.get("fov", self.fov))


def subject_center(scene):
    actors = scene.actors
    if not actors:
        return (0.0, 1.0, 0.0), 2.0
    hmax = max(a.model.height_blocks() * a.scale for a in actors)
    cx = sum(a.at[0] for a in actors) / len(actors)
    cz = sum(a.at[2] for a in actors) / len(actors)
    return (cx, hmax * 0.55, cz), hmax


def all_actors_box(scene):
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    found = False
    for a in scene.actors:
        for part in a.model.parts:
            for c in part.corners:
                p = mu.transform_point(a.matrix, c)
                found = True
                for i in range(3):
                    lo[i] = min(lo[i], p[i])
                    hi[i] = max(hi[i], p[i])
    if not found:
        return ((-1, 0, -1), (1, 2, 1))
    return (tuple(lo), tuple(hi))


def fit_eye(scene, eye, target, fov_deg, aspect, margin=1.12):
    """Push the eye back until every actor fits inside the frame."""
    lo, hi = all_actors_box(scene)
    c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
    w = hi[0] - lo[0]
    h = hi[1] - lo[1]
    d = hi[2] - lo[2]
    radius = 0.5 * math.sqrt(w * w + h * h + d * d)
    if radius < 0.1:
        return eye
    vfov = math.radians(fov_deg)
    hfov = 2.0 * math.atan(math.tan(vfov * 0.5) * aspect)
    half = min(vfov, hfov) * 0.5
    required = radius / math.tan(half) * margin
    vec = (eye[0] - c[0], eye[1] - c[1], eye[2] - c[2])
    dist = math.sqrt(vec[0] ** 2 + vec[1] ** 2 + vec[2] ** 2)
    if dist < 1e-6:
        return (c[0], c[1] + required * 0.25, c[2] + required)
    if dist >= required:
        return eye
    k = required / dist
    return (c[0] + vec[0] * k, max(0.5, c[1] + vec[1] * k), c[2] + vec[2] * k)


def subject_box(scene):
    """World AABB of the framed subject."""
    a = scene.primary()
    if a is None:
        return ((-1, 0, -1), (1, 2, 1))
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for part in a.model.parts:
        for c in part.corners:
            p = mu.transform_point(a.matrix, c)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return (tuple(lo), tuple(hi))


def build_path(scene, data):
    """Create the camera path from the scene camera block."""
    cam = data.get("camera") or {}
    fov = float(cam.get("fov", 45))
    center, height = subject_center(scene)
    keys = []
    explicit = cam.get("path") or []
    if explicit:
        for k in explicit:
            pos = k.get("pos") or [0, 3, 8]
            tgt = k.get("target")
            if tgt is None:
                tgt = center
            keys.append({"t": float(k.get("t", 0)), "eye": tuple(float(v) for v in pos),
                         "target": tuple(float(v) for v in tgt),
                         "fov": float(k.get("fov", fov)), "ease": k.get("ease", "smoothstep")})
        keys.sort(key=lambda k: k["t"])
        _fit_keys(scene, keys, fov)
        return CameraPath(keys, fov)

    name = cam.get("preset") or "establishing_dolly"
    preset = presets.cameras().get(name) or presets.cameras()["establishing_dolly"]
    p = dict(preset.get("params") or {})
    dur = scene.duration
    angle = float(p.get("angle", 15))
    subj = scene.primary()
    if subj is not None:
        # presets are written for a subject facing the camera: sit in front of it
        angle += 180.0 + float(subj.yaw)

    def eye_at(dist, hgt, ang):
        r = math.radians(ang)
        return (center[0] + math.sin(r) * dist,
                max(0.4, center[1] - 0.55 * height + hgt),
                center[2] + math.cos(r) * dist)

    if name == "establishing_dolly":
        keys = [{"t": 0, "eye": eye_at(float(p.get("start_distance", 9)), float(p.get("height", 2.2)), angle), "target": center},
                {"t": dur, "eye": eye_at(float(p.get("end_distance", 6)), float(p.get("height", 2.2)), angle + 6), "target": center}]
    elif name == "orbit_slow":
        d = float(p.get("distance", 7.5))
        h = float(p.get("height", 2.4))
        arc = float(p.get("arc", 45))
        steps = 4
        for i in range(steps + 1):
            a = angle - arc * 0.5 + arc * (i / steps)
            keys.append({"t": dur * i / steps, "eye": eye_at(d, h, a), "target": center})
    elif name == "push_in":
        keys = [{"t": 0, "eye": eye_at(float(p.get("start_distance", 8.5)), float(p.get("height", 1.8)), angle), "target": center},
                {"t": dur, "eye": eye_at(float(p.get("end_distance", 5.0)), float(p.get("height", 1.8)), angle), "target": center}]
    elif name == "tracking_follow":
        d = float(p.get("distance", 7))
        h = float(p.get("height", 1.6))
        keys = [{"t": 0, "eye": (center[0] + d, center[1] - 0.2, center[2] + d * 0.15), "target": center},
                {"t": dur, "eye": (center[0] + d, center[1] - 0.2, center[2] + d * 0.15), "target": center, "ease": "linear"}]
    elif name == "close_up":
        d = float(p.get("distance", 2.6))
        keys = [{"t": 0, "eye": eye_at(d, float(p.get("height", 1.75)), angle), "target": (center[0], center[1] + height * 0.28, center[2])}]
    elif name == "over_shoulder":
        d = float(p.get("distance", 3.4))
        side = float(p.get("side", 1))
        keys = [{"t": 0, "eye": eye_at(d, float(p.get("height", 1.9)), angle + 25 * side),
                 "target": (center[0], center[1] + height * 0.2, center[2])}]
    elif name == "crane_up":
        d = float(p.get("distance", 8))
        keys = [{"t": 0, "eye": eye_at(d, float(p.get("start_height", 0.6)), angle), "target": center},
                {"t": dur, "eye": eye_at(d, float(p.get("end_height", 5.5)), angle + 10), "target": center}]
    elif name == "parallax_pan":
        d = float(p.get("distance", 6.5))
        h = float(p.get("height", 1.7))
        travel = float(p.get("travel", 4))
        keys = [{"t": 0, "eye": (center[0] - travel * 0.5, center[1] - 0.4 + h, center[2] + d), "target": center},
                {"t": dur, "eye": (center[0] + travel * 0.5, center[1] - 0.4 + h, center[2] + d), "target": center, "ease": "linear"}]
    else:
        keys = [{"t": 0, "eye": eye_at(7, 2.2, angle), "target": center}]

    for k in keys:
        k.setdefault("fov", fov)
    _fit_keys(scene, keys, fov)
    if scene.loop and len(keys) > 1:
        first = keys[0]
        last = keys[-1]
        if first["t"] > 0:
            keys.insert(0, dict(first, t=0))
    return CameraPath(keys, fov)


def top_of_subject(scene):
    lo, hi = subject_box(scene)
    return ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5), hi[1] - lo[1]


def _fit_keys(scene, keys, fov):
    aspect = scene.width / float(scene.height)
    lo, hi = all_actors_box(scene)
    center = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
    multi = len(scene.actors) > 1
    for k in keys:
        if multi:
            tx, ty, tz = k["target"]
            k["target"] = (center[0], min(center[1], ty + 0.4), center[2])
        k["eye"] = fit_eye(scene, k["eye"], k["target"], float(k.get("fov", fov)), aspect)
