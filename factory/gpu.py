"""GPU rasteriser: the same triangles, drawn with torch tensor kernels.

Selected by ``render --gpu`` (or ``FACTORY_GPU=1``). Needs torch; uses CUDA
when it is there and plain CPU tensors otherwise, which is how the tests
compare it against :mod:`factory.raster` pixel by pixel.

Math mirrors ``raster.draw_triangle`` / ``draw_triangle_shadow``: same
barycentrics, same truncation (``int()``) and same clamping order.
"""

import math

try:
    import torch
except ImportError:  # torch is optional: only needed for --gpu
    torch = None


class GpuMissing(RuntimeError):
    pass


def available():
    """torch can draw the frames (on CUDA when it is there, else on CPU)."""
    return torch is not None


def cuda():
    return torch is not None and torch.cuda.is_available()


def device_name():
    if not cuda():
        return None
    return torch.cuda.get_device_name(0)


class Target:
    """Same surface as raster.Target: .w, .h, .rgb, .zbuf, .clear(), .png()."""

    def __init__(self, width, height, dev=None):
        if torch is None:
            raise GpuMissing("torch is not installed; --gpu needs torch")
        self.w = width
        self.h = height
        self.dev = dev or (torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu"))
        # float64 on CPU so the tests can match the reference; float32 on the GPU
        self.dt = torch.float64 if self.dev.type == "cpu" else torch.float32
        self.rgb = torch.zeros(width * height * 3, dtype=torch.uint8, device=self.dev)
        self.zbuf = torch.zeros(width * height, dtype=self.dt, device=self.dev)
        self.zeros = self.zbuf
        self._tex = {}

    def clear(self, bg):
        bg_t = torch.frombuffer(bytearray(bg), dtype=torch.uint8).to(self.dev)
        self.rgb.view(-1, 3)[:] = bg_t.view(-1, 3)
        self.zbuf.zero_()

    def pixels(self):
        return self.rgb.cpu().numpy().tobytes()

    def png(self):
        from .raster import png_bytes
        return png_bytes(self.w, self.h, self.pixels())

    def texture(self, tex):
        hit = self._tex.get(id(tex))
        if hit is None or hit[0] is not tex:
            t = torch.frombuffer(bytearray(tex), dtype=torch.uint8).to(self.dev)
            self._tex[id(tex)] = (tex, t)
            return t
        return hit[1]


def _bbox(tgt, ax, ay, bx, by, cx, cy):
    minx = max(0, int(math.floor(min(ax, bx, cx))))
    maxx = min(tgt.w - 1, int(math.ceil(max(ax, bx, cx))))
    miny = max(0, int(math.floor(min(ay, by, cy))))
    maxy = min(tgt.h - 1, int(math.ceil(max(ay, by, cy))))
    return minx, maxx, miny, maxy


def _coverage(tgt, ax, ay, az, bx, by, bz, cx, cy, cz):
    """Barycentrics, depth and pixel indices over the triangle's bounding box."""
    minx, maxx, miny, maxy = _bbox(tgt, ax, ay, bx, by, cx, cy)
    if minx > maxx or miny > maxy:
        return None
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if -1e-9 < area < 1e-9:
        return None
    inv_area = 1.0 / area
    d0dx = (by - cy) * inv_area
    d0dy = (cx - bx) * inv_area
    d1dx = (cy - ay) * inv_area
    d1dy = (ax - cx) * inv_area
    px = minx + 0.5
    py = miny + 0.5
    l0_row = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) * inv_area
    l1_row = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) * inv_area

    dev, dt = tgt.dev, tgt.dt
    cols = maxx - minx + 1
    rows_n = maxy - miny + 1
    ys = torch.arange(rows_n, dtype=dt, device=dev)
    xs = torch.arange(cols, dtype=dt, device=dev)
    l0 = (l0_row + d0dy * ys)[:, None] + d0dx * xs[None, :]
    l1 = (l1_row + d1dy * ys)[:, None] + d1dx * xs[None, :]
    l2 = 1.0 - l0 - l1
    coverage = (l0 >= 0.0) & (l1 >= 0.0) & (l2 >= 0.0)
    z = l0 * az + l1 * bz + l2 * cz
    idx = (torch.arange(miny, maxy + 1, dtype=torch.int64, device=dev)[:, None] * tgt.w
           + torch.arange(minx, maxx + 1, dtype=torch.int64, device=dev)[None, :])
    return l0, l1, l2, z, idx, coverage


def _write(tgt, idx, mask, z, colors):
    if not bool(mask.any()):
        return
    sel = idx[mask]
    tgt.zbuf[sel] = z[mask]
    tgt.rgb.view(-1, 3)[sel] = colors[mask]


def _uv(tgt, l0, l1, l2, z, ua, va, ub, vb, uc, vc, az, bz, cz):
    inv = 1.0 / z
    u = (l0 * (ua * az) + l1 * (ub * bz) + l2 * (uc * cz)) * inv
    v = (l0 * (va * az) + l1 * (vb * bz) + l2 * (vc * cz)) * inv
    return u, v


def draw_triangle(tgt, ax, ay, az, bx, by, bz, cx, cy, cz,
                  ua, va, ub, vb, uc, vc, tex, tex_w, tex_h,
                  light, fog_color, fog_t, flat=None, blend=0.0):
    got = _coverage(tgt, ax, ay, az, bx, by, bz, cx, cy, cz)
    if got is None:
        return
    l0, l1, l2, z, idx, coverage = got
    fog_t = 0.0 if fog_t < 0.0 else (1.0 if fog_t > 1.0 else fog_t)
    keep = 1.0 - fog_t
    dev, dt = tgt.dev, tgt.dt
    mask = coverage & (z > tgt.zbuf[idx])

    if flat is not None and blend > 0.0:
        k = max(0.0, 1.0 - blend)
        base = tgt.rgb.view(-1, 3)[idx].to(dt) * k
        _write(tgt, idx, mask, z, base.to(torch.uint8))
        return

    if flat is not None:
        r = min(255, max(0, int(flat[0] * light)))
        g = min(255, max(0, int(flat[1] * light)))
        b = min(255, max(0, int(flat[2] * light)))
        if fog_t > 0.0:
            r = int(r * keep + fog_color[0] * fog_t)
            g = int(g * keep + fog_color[1] * fog_t)
            b = int(b * keep + fog_color[2] * fog_t)
        colors = torch.tensor([r, g, b], dtype=torch.uint8, device=dev).expand(
            idx.shape[0], idx.shape[1], 3)
        _write(tgt, idx, mask, z, colors)
        return

    u, v = _uv(tgt, l0, l1, l2, z, ua, va, ub, vb, uc, vc, az, bz, cz)
    tx = (u * tex_w).to(torch.int64).clamp(0, tex_w - 1)
    ty = (v * tex_h).to(torch.int64).clamp(0, tex_h - 1)
    tdata = tgt.texture(tex)
    base = (ty * tex_w + tx) * 3
    pick = torch.stack([tdata[base], tdata[base + 1], tdata[base + 2]], dim=-1).to(dt) * light
    rgb = pick.to(torch.int64)
    if fog_t > 0.0:
        rgb = (rgb.to(dt) * keep + torch.tensor(fog_color, dtype=dt, device=dev) * fog_t).to(torch.int64)
    _write(tgt, idx, mask, z, rgb.clamp(max=255).to(torch.uint8))


def draw_triangle_shadow(tgt, ax, ay, az, bx, by, bz, cx, cy, cz,
                         ua, va, ub, vb, uc, vc, tex, tex_w, strength):
    got = _coverage(tgt, ax, ay, az, bx, by, bz, cx, cy, cz)
    if got is None:
        return
    l0, l1, l2, z, idx, coverage = got
    u, v = _uv(tgt, l0, l1, l2, z, ua, va, ub, vb, uc, vc, az, bz, cz)
    fx = u * tex_w - 0.5
    fy = v * tex_w - 0.5
    x0 = torch.floor(fx)
    y0 = torch.floor(fy)
    ax = fx - x0
    ay = fy - y0
    x0 = x0.to(torch.int64).clamp(0, tex_w - 1)
    y0 = y0.to(torch.int64).clamp(0, tex_w - 1)
    x1 = (x0 + 1).clamp(0, tex_w - 1)
    y1 = (y0 + 1).clamp(0, tex_w - 1)
    tdata = tgt.texture(tex)

    def texel(tx, ty):
        return tdata[((ty * tex_w + tx) * 3)].to(tgt.dt)

    a = (texel(x0, y0) * (1.0 - ax) * (1.0 - ay)
         + texel(x1, y0) * ax * (1.0 - ay)
         + texel(x0, y1) * (1.0 - ax) * ay
         + texel(x1, y1) * ax * ay) / 255.0
    k = 1.0 - a * strength
    colors = (tgt.rgb.view(-1, 3)[idx].to(tgt.dt) * k[:, :, None]).to(torch.uint8)
    _write(tgt, idx, coverage & (a > 0.02) & (z > tgt.zbuf[idx]), z, colors)


def draw_disc(tgt, x, y, radius, color):
    r = int(radius)
    if r <= 0:
        return
    color_t = torch.tensor(list(color), dtype=torch.uint8, device=tgt.dev)
    cx = int(x)
    cy = int(y)
    flat = tgt.rgb.view(-1, 3)
    for yy in range(max(0, cy - r), min(tgt.h, cy + r + 1)):
        dy = yy - cy
        span = int(math.sqrt(max(0.0, r * r - dy * dy)))
        x0 = max(0, cx - span)
        x1 = min(tgt.w, cx + span + 1)
        if x1 > x0:
            flat[yy * tgt.w + x0:yy * tgt.w + x1] = color_t


def draw_dot(tgt, x, y, color, size=1):
    color_t = torch.tensor(list(color), dtype=torch.uint8, device=tgt.dev)
    flat = tgt.rgb.view(-1, 3)
    for yy in range(int(y), int(y) + size):
        if yy < 0 or yy >= tgt.h:
            continue
        for xx in range(int(x), int(x) + size):
            if 0 <= xx < tgt.w:
                flat[yy * tgt.w + xx] = color_t
