"""Build the internal scene: models, actors, props, ground and sky."""

import math

from . import mathutil as mu
from . import presets
from .texture import Atlas, parse_color

FACES = (
    (0, 1, 5, 4, 0, 0, -1),
    (3, 2, 6, 7, 0, 0, 1),
    (0, 3, 7, 4, -1, 0, 0),
    (1, 2, 6, 5, 1, 0, 0),
    (4, 5, 6, 7, 0, 1, 0),
    (0, 1, 2, 3, 0, -1, 0),
)

FACING_YAW = {"north": 0.0, "east": 90.0, "south": 180.0, "west": 270.0}


class Part:
    __slots__ = ("bone", "corners", "faces", "lo", "hi")

    def __init__(self, bone, corners, faces):
        self.bone = bone
        self.corners = corners
        self.faces = faces
        self.lo = (min(c[0] for c in corners), min(c[1] for c in corners), min(c[2] for c in corners))
        self.hi = (max(c[0] for c in corners), max(c[1] for c in corners), max(c[2] for c in corners))


class Model:
    def __init__(self, name, palette=None):
        self.name = name
        self.atlas = Atlas(palette=palette)
        self.bone_names = []
        self.bone_parent = []
        self.bone_pivot = []
        self.parts = []
        self.regions = {}

    def bone_index(self, name):
        try:
            return self.bone_names.index(name)
        except ValueError:
            return None

    def bone_aabbs(self):
        out = {}
        for p in self.parts:
            cur = out.get(p.bone)
            if cur is None:
                out[p.bone] = [list(p.lo), list(p.hi)]
            else:
                for i in range(3):
                    cur[0][i] = min(cur[0][i], p.lo[i])
                    cur[1][i] = max(cur[1][i], p.hi[i])
        return out

    def height_blocks(self):
        if not self.parts:
            return 1.0
        return max(p.hi[1] for p in self.parts) / 16.0


def build_model(name, definition, palette=None):
    m = Model(name, palette)
    if not isinstance(definition, dict):
        raise ValueError("model %r must be an object" % name)
    bones = definition.get("bones") or []
    if not bones:
        bones = [{"name": "root", "parent": None, "pivot": [0, 0, 0]}]
    for b in bones:
        m.bone_names.append(str(b.get("name", "root")))
        m.bone_parent.append(None)
        m.bone_pivot.append(tuple(float(v) for v in (b.get("pivot") or [0, 0, 0])))
    for i, b in enumerate(bones):
        parent = b.get("parent")
        if parent:
            idx = m.bone_index(parent)
            if idx is None:
                raise ValueError("model %r: bone %r has unknown parent %r"
                                 % (name, m.bone_names[i], parent))
            m.bone_parent[i] = idx

    paint = definition.get("paint") or {}
    for region, spec in paint.items():
        if not isinstance(spec, dict):
            raise ValueError("model %r: paint region %r must be an object" % (name, region))
        m.atlas.add(region, spec)

    parts = definition.get("parts") or []
    if not parts:
        raise ValueError("model %r has no parts" % name)
    for prt in parts:
        bone = prt.get("bone", "root")
        bi = m.bone_index(bone)
        if bi is None:
            raise ValueError("model %r: part uses unknown bone %r" % (name, bone))
        frm = [float(v) for v in prt.get("from", [0, 0, 0])]
        size = [float(v) for v in prt.get("size", [1, 1, 1])]
        if min(size) <= 0:
            raise ValueError("model %r: part size must be greater than 0 (got %r)" % (name, size))
        x0, y0, z0 = frm
        x1, y1, z1 = x0 + size[0], y0 + size[1], z0 + size[2]
        corners = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                   (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
        uv_name = prt.get("uv", "base")
        if uv_name not in m.atlas.rects:
            m.atlas.add(uv_name, {"color": "#8a8a8a"})
        u0, v0, u1, v1 = m.atlas.uv(uv_name)
        face_name = prt.get("uv_face") or (uv_name + "_face")
        if face_name in m.atlas.rects:
            f0, f1, f2, f3 = m.atlas.uv(face_name)
        else:
            f0, f1, f2, f3 = u0, v0, u1, v1
        faces = []
        for idx, (i0, i1, i2, i3, nx, ny, nz) in enumerate(FACES):
            if idx == 0:
                faces.append((i0, i1, i2, i3, f0, f1, f2, f3, nx, ny, nz))
            else:
                faces.append((i0, i1, i2, i3, u0, v0, u1, v1, nx, ny, nz))
        m.parts.append(Part(bi, corners, faces))
    return m


def model_matrix(at, yaw=0.0, scale=1.0, rot=(0.0, 0.0, 0.0)):
    m = mu.mat_translate(at[0], at[1], at[2])
    m = mu.mat_mul(m, mu.mat_rot_y(yaw))
    if rot[0] or rot[1] or rot[2]:
        m = mu.mat_mul(m, mu.mat_from_euler_zyx(rot[0], rot[1], rot[2]))
    s = scale / 16.0
    return mu.mat_mul(m, mu.mat_scale(s, s, s))


class Obj:
    """A placed model (actor or prop)."""

    __slots__ = ("model", "matrix", "kind", "name", "role", "shadow", "at", "yaw", "scale", "collide")

    def __init__(self, model, matrix, kind="prop", name="", role="secondary",
                 shadow=False, at=(0, 0, 0), yaw=0.0, scale=1.0, collide=True):
        self.model = model
        self.matrix = matrix
        self.kind = kind
        self.name = name
        self.role = role
        self.shadow = shadow
        self.at = at
        self.yaw = yaw
        self.scale = scale
        self.collide = collide


class Scene:
    def __init__(self, data):
        self.data = data
        meta = data.get("meta") or {}
        self.meta = meta
        self.width = 720 if meta.get("orientation", "vertical") == "vertical" else 1280
        self.height = 1280 if meta.get("orientation", "vertical") == "vertical" else 720
        if meta.get("hd"):
            self.width *= 1.5
            self.height *= 1.5
            self.width = int(self.width)
            self.height = int(self.height)
        self.fps = int(meta.get("fps", 24))
        self.duration = float(meta.get("duration", 8))
        self.seed = int(meta.get("seed", 1))
        self.loop = bool(meta.get("loop", True))
        raw_palette = data.get("palette") or {}
        self.palette = {k: parse_color(v, raw_palette) for k, v in raw_palette.items()}

        self.models = {}
        self.actors = []
        self.props = []
        self.ground = data.get("world", {}).get("ground") or {}
        self.sky = data.get("world", {}).get("sky") or {}
        self.fog = data.get("world", {}).get("fog") or {}
        self.light = data.get("world", {}).get("light") or {}

    # ------------------------------------------------------------------ build
    def build(self):
        if getattr(self, "built", False):
            return
        self.built = True
        data = self.data
        declared = data.get("models") or {}
        for name, d in declared.items():
            self.models[name] = build_model(name, d, self.palette)

        for a in data.get("actors") or []:
            model_name = a.get("model") or "humanoid_basic"
            model = self._model_for(model_name, a.get("import"))
            at = tuple(float(v) for v in (a.get("at") or [0, 0, 0]))
            yaw = FACING_YAW.get(a.get("facing", "north"), 0.0)
            scale = float(a.get("scale", 1.0))
            name = a.get("name") or model_name
            obj = Obj(model, model_matrix(at, yaw, scale), kind="actor", name=name,
                      role=a.get("role", "primary"), shadow=bool(a.get("shadow", True)),
                      at=at, yaw=yaw, scale=scale)
            self.actors.append(obj)

        for p in (data.get("world") or {}).get("props") or []:
            model_name = p.get("model") or p.get("preset")
            if not model_name:
                continue
            model = self._model_for(model_name, None)
            at = tuple(float(v) for v in (p.get("at") or [0, 0, 0]))
            rot = tuple(float(v) for v in (p.get("rotate") or [0, 0, 0]))
            scale = float(p.get("scale", 1.0))
            self.props.append(Obj(model, model_matrix(at, 0.0, scale, rot), kind="prop",
                                  name=model_name, at=at, scale=scale,
                                  collide=bool(p.get("collide", True))))

        self._build_ground()
        self._resolve_sky()

    def _model_for(self, name, import_path=None):
        if name in self.models:
            return self.models[name]
        definition = presets.resolve_model(name)
        if definition is None:
            raise KeyError("unknown model %r (not declared in `models`, not in the library)" % name)
        m = build_model(name, definition, self.palette)
        self.models[name] = m
        return m

    def _build_ground(self):
        cfg = self.ground or {}
        pattern = cfg.get("pattern", "grass")
        c1 = parse_color(cfg.get("color") or "#6a8f3a", self.palette)
        c2 = parse_color(cfg.get("color2") or "#5d7f33", self.palette)
        tile = float(cfg.get("tile", 1.0))
        size = float(cfg.get("size", 40))
        step = 4.0
        quads = []
        n = int(size / step)
        for i in range(-n, n):
            for j in range(-n, n):
                x0 = i * step
                z0 = j * step
                x1 = x0 + step
                z1 = z0 + step
                col = ground_color(pattern, i, j, c1, c2, self.seed)
                quads.append(((x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1), col))
        self.ground_quads = quads

    def _resolve_sky(self):
        cfg = self.sky or {}
        base = presets.skies().get(cfg.get("preset", "day_clear")) or presets.skies()["day_clear"]
        top = parse_color(cfg.get("top") or base.get("top", "#4a8fd8"), self.palette)
        horizon = parse_color(cfg.get("horizon") or base.get("horizon", "#bfe0f5"), self.palette)
        bottom = parse_color(cfg.get("bottom") or base.get("bottom", "#a9cfe8"), self.palette)
        stars = base.get("stars", False)
        if cfg.get("stars") is not None:
            stars = bool(cfg.get("stars"))
        sun = base.get("sun")
        if cfg.get("sun") is not None:
            sun = cfg.get("sun")
        self.sky_colors = (top, horizon, bottom)
        self.sky_stars = stars
        self.sky_sun = sun
        self.fog_color = parse_color(self.fog.get("color") or "#%02x%02x%02x" % horizon)

    def actor_by_name(self, name):
        for a in self.actors:
            if a.name == name:
                return a
        return None

    def primary(self):
        for a in self.actors:
            if a.role == "primary":
                return a
        return self.actors[0] if self.actors else None

    def frame_count(self):
        return max(1, int(round(self.duration * self.fps)))


def ground_color(pattern, i, j, c1, c2, seed):
    if pattern == "flat":
        return c1
    h = (i * 73856093) ^ (j * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) & 0x7FFFFFFF
    if pattern == "checker":
        return c1 if (i + j) % 2 == 0 else c2
    k = h % 100
    if pattern == "grass":
        return mix_color(c1, c2, k / 130.0)
    if pattern == "dirt":
        return mix_color(c1, c2, k / 180.0)
    if pattern == "sand":
        return mix_color(c1, c2, k / 320.0)
    if pattern == "stone":
        return mix_color(c1, c2, k / 210.0)
    return c1


def mix_color(a, b, t):
    if t < 0.0:
        t = 0.0
    if t > 1.0:
        t = 1.0
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))
