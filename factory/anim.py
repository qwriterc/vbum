"""Animation: explicit channels, procedural motion presets, bone matrices."""

import math

from . import mathutil as mu
from . import presets

TAU = math.pi * 2.0


def _ease(name, t):
    return mu.ease(name, t)


def sample_keys(keys, t, loop):
    """Sample a list of {t, v:[x,y,z], ease} at time t."""
    if not keys:
        return (0.0, 0.0, 0.0)
    n = len(keys)
    if n == 1:
        v = keys[0].get("v") or [0, 0, 0]
        return tuple(float(x) for x in v[:3])
    if t <= keys[0].get("t", 0.0):
        v = keys[0].get("v") or [0, 0, 0]
        return tuple(float(x) for x in v[:3])
    for i in range(1, n):
        k0 = keys[i - 1]
        k1 = keys[i]
        t0 = float(k0.get("t", 0.0))
        t1 = float(k1.get("t", 0.0))
        if t <= t1 or i == n - 1:
            span = t1 - t0
            u = 1.0 if span <= 1e-9 else (t - t0) / span
            u = _ease(k1.get("ease", "smoothstep"), u)
            a = k0.get("v") or [0, 0, 0]
            b = k1.get("v") or [0, 0, 0]
            return (a[0] + (b[0] - a[0]) * u,
                    a[1] + (b[1] - a[1]) * u,
                    a[2] + (b[2] - a[2]) * u)
    return (0.0, 0.0, 0.0)


def preset_pose(name, params, t, duration):
    """Return {bone: {'rotation': [x,y,z], 'position': [x,y,z]}} for a preset."""
    lib = presets.motions()
    lib.get(name, {})
    p = dict(lib.get(name, {}).get("params") or {})
    p.update(params or {})
    out = {}

    def rot(bone, x=0.0, y=0.0, z=0.0):
        e = out.setdefault(bone, {"rotation": [0.0, 0.0, 0.0], "position": [0.0, 0.0, 0.0]})
        e["rotation"][0] += x
        e["rotation"][1] += y
        e["rotation"][2] += z

    def pos(bone, x=0.0, y=0.0, z=0.0):
        e = out.setdefault(bone, {"rotation": [0.0, 0.0, 0.0], "position": [0.0, 0.0, 0.0]})
        e["position"][0] += x
        e["position"][1] += y
        e["position"][2] += z

    phase = TAU * float(p.get("speed", 1.0)) * (t / max(duration, 1e-6))

    if name in ("walk_cycle", "run_cycle"):
        amp = float(p.get("amp", 34))
        arm = float(p.get("arm_amp", 26))
        bob = float(p.get("bob", 0.6))
        lean = float(p.get("lean", 0))
        s = math.sin(phase)
        rot("leg_l", x=amp * s)
        rot("leg_r", x=-amp * s)
        rot("arm_l", x=-arm * s)
        rot("arm_r", x=arm * s)
        pos("body", y=-abs(bob) * abs(math.cos(phase)) * 1.5)
        if lean:
            rot("body", x=lean)
    elif name == "idle_breath":
        amp = float(p.get("amp", 1.6))
        sway = float(p.get("sway", 1.2))
        s = math.sin(phase)
        pos("body", y=amp * 0.25 * s)
        rot("leg_l", z=-sway * 0.3 * s)
        rot("leg_r", z=sway * 0.3 * s)
        rot("body", x=amp * 0.35 * s)
        rot("head", x=-amp * 0.2 * s)
        rot("arm_l", z=-sway * s)
        rot("arm_r", z=sway * s)
    elif name == "wave":
        arm = p.get("arm", "arm_r")
        lift = float(p.get("lift", 150))
        amp = float(p.get("amp", 28))
        s = math.sin(TAU * float(p.get("speed", 1.6)) * t)
        if arm == "arm_l":
            rot("arm_l", z=-lift + amp * s)
        else:
            rot("arm_r", z=lift - amp * s)
        rot("head", x=-3)
    elif name == "spin":
        turns = float(p.get("turns", 1))
        delay = float(p.get("delay", 0.2))
        u = (t - delay) / max(duration - 2 * delay, 1e-6)
        u = mu.clamp(u, 0.0, 1.0)
        rot("root", y=360.0 * turns * mu.smoothstep(u))
    elif name == "talk_gesture":
        amp = float(p.get("amp", 18))
        speed = float(p.get("speed", 0.9))
        nod = float(p.get("nod", 4))
        a = math.sin(TAU * speed * t)
        b = math.sin(TAU * speed * t * 1.7 + 1.1)
        rot("arm_l", x=-20 - amp * a, z=-12)
        rot("arm_r", x=-18 - amp * b, z=12)
        rot("head", x=nod * a, y=6 * b)
    elif name == "look_around":
        rng = float(p.get("range", 32))
        speed = float(p.get("speed", 0.5))
        rot("head", y=rng * math.sin(TAU * speed * t))
        rot("body", y=rng * 0.25 * math.sin(TAU * speed * t))
    elif name == "jump":
        h = float(p.get("height", 1.2))
        at = float(p.get("at", 0.35))
        ln = float(p.get("length", 0.55))
        u = (t - at) / max(ln, 1e-6)
        if 0.0 <= u <= 1.0:
            arc = math.sin(math.pi * u)
            pos("root", y=h * 16.0 * arc)
            rot("leg_l", x=25 * arc)
            rot("leg_r", x=25 * arc)
            rot("arm_l", x=-40 * arc)
            rot("arm_r", x=-40 * arc)
    elif name == "sit":
        bend = float(p.get("bend", 88))
        rot("leg_l", x=bend)
        rot("leg_r", x=bend)
        pos("body", y=-6.0)
        rot("body", x=4)
    elif name == "swing":
        amp = float(p.get("amp", 70))
        speed = float(p.get("speed", 0.8))
        s = math.sin(TAU * speed * t)
        rot("arm_r", x=-40 + amp * s, z=18)
        rot("body", y=12 * s)
    elif name == "celebrate":
        amp = float(p.get("amp", 150))
        speed = float(p.get("speed", 1.2))
        bounce = float(p.get("bounce", 0.5))
        s = math.sin(TAU * speed * t)
        rot("arm_l", z=-amp)
        rot("arm_r", z=amp)
        pos("root", y=abs(bounce) * 16.0 * 0.2 * abs(math.sin(phase)))
        rot("body", x=-4 + 3 * s)
        rot("head", x=-6)
    return out


def actor_channel_pose(actor_data, t, duration, loop):
    """Explicit per-bone channels for one actor."""
    out = {}
    for bone, chans in (actor_data or {}).items():
        if not isinstance(chans, dict):
            continue
        entry = out.setdefault(bone, {"rotation": [0.0, 0.0, 0.0], "position": [0.0, 0.0, 0.0]})
        for chan in ("rotation", "position"):
            keys = chans.get(chan)
            if keys:
                v = sample_keys(keys, t, loop)
                for i in range(3):
                    entry[chan][i] += v[i]
    return out


def preset_window(item, t, duration):
    """Local time and length for a timed preset, or None when the beat is idle.

    A preset with no ``at`` runs for the whole clip. With ``at`` it is a beat:
    it plays from ``at`` for ``length`` seconds and contributes nothing outside.
    """
    at = item.get("at")
    if at is None:
        return t, duration
    at = float(at)
    length = float(item.get("length") or 1.0)
    if t < at or t > at + length:
        return None
    return t - at, length


def combine(a, b):
    out = {}
    for src in (a, b):
        for bone, e in src.items():
            dst = out.setdefault(bone, {"rotation": [0.0, 0.0, 0.0], "position": [0.0, 0.0, 0.0]})
            for chan in ("rotation", "position"):
                for i in range(3):
                    dst[chan][i] += e[chan][i]
    return out


def bone_matrices(model, pose):
    """Model-space matrix per bone index for one pose."""
    mats = [None] * len(model.bone_names)
    for i, name in enumerate(model.bone_names):
        e = pose.get(name)
        if e:
            rx, ry, rz = e["rotation"]
            px, py, pz = e["position"]
        else:
            rx = ry = rz = px = py = pz = 0.0
        local = mu.mat_translate(px, py, pz)
        rota = mu.mat_from_euler_zyx(rx, ry, rz)
        pivot = model.bone_pivot[i]
        local = mu.mat_mul(local, mu.mat_about(pivot, rota))
        parent = model.bone_parent[i]
        mats[i] = local if parent is None else mu.mat_mul(mats[parent], local)
    return mats
