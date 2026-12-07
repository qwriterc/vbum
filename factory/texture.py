"""Texture atlas with shelf packing and simple paint rules."""

import math

CELL = 16
ATLAS_SIZES = (64, 128, 256)


class AtlasFull(Exception):
    pass


class Atlas:
    """A square texture atlas holding 16x16 cells for named paint regions."""

    def __init__(self, size=64, cell=CELL):
        self.size = size
        self.cell = cell
        self.data = bytearray(size * size * 3)
        self.cols = size // cell
        self.used = 0
        self.rects = {}
        self.order = []

    def _alloc(self):
        while self.used >= self.cols * self.cols:
            if self.size >= ATLAS_SIZES[-1]:
                raise AtlasFull(
                    "texture atlas is full at %dx%d: reduce the number of named "
                    "paint regions or merge them" % (self.size, self.size))
            self.grow()
        idx = self.used
        self.used += 1
        return idx

    def grow(self):
        new_size = self.size * 2
        if new_size > ATLAS_SIZES[-1]:
            raise AtlasFull("texture atlas cannot grow past %d" % ATLAS_SIZES[-1])
        new = Atlas(new_size, self.cell)
        new.rects = dict(self.rects)
        new.used = self.used
        # copy old pixels into the same cell grid origin
        for y in range(self.size):
            src = y * self.size * 3
            dst = y * new_size * 3
            new.data[dst:dst + self.size * 3] = self.data[src:src + self.size * 3]
        self.size = new_size
        self.data = new.data
        self.cols = new.cols

    def add(self, name, paint):
        """Reserve a cell for `name` and paint it. Returns (u0, v0, u1, v1)."""
        if name in self.rects:
            return self.rects[name]
        idx = self._alloc()
        cx = (idx % self.cols) * self.cell
        cy = (idx // self.cols) * self.cell
        rect = (cx, cy, cx + self.cell, cy + self.cell)
        self.rects[name] = rect
        self.order.append(name)
        self.paint_region(rect, paint)
        return rect

    def paint_region(self, rect, paint):
        x0, y0, x1, y1 = rect
        base = parse_color(paint.get("color", "#808080"))
        for y in range(y0, y1):
            row = (y * self.size + x0) * 3
            for x in range(x0, x1):
                p = row + (x - x0) * 3
                self.data[p] = base[0]
                self.data[p + 1] = base[1]
                self.data[p + 2] = base[2]
        for r in paint.get("rects", []) or []:
            col = parse_color(r.get("color", "#ffffff"))
            rx = int(r.get("x", 0))
            ry = int(r.get("y", 0))
            rw = max(1, int(r.get("w", 1)))
            rh = max(1, int(r.get("h", 1)))
            for y in range(ry, min(y1 - y0, ry + rh)):
                for x in range(rx, min(x1 - x0, rx + rw)):
                    if x < 0 or y < 0:
                        continue
                    p = ((y0 + y) * self.size + x0 + x) * 3
                    self.data[p] = col[0]
                    self.data[p + 1] = col[1]
                    self.data[p + 2] = col[2]
        for px in paint.get("pixels", []) or []:
            if not isinstance(px, (list, tuple)) or len(px) < 3:
                continue
            x, y = int(px[0]), int(px[1])
            if x < 0 or y < 0 or x >= (x1 - x0) or y >= (y1 - y0):
                continue
            col = parse_color(px[2])
            p = ((y0 + y) * self.size + x0 + x) * 3
            self.data[p] = col[0]
            self.data[p + 1] = col[1]
            self.data[p + 2] = col[2]

    def uv(self, name):
        r = self.rects[name]
        s = float(self.size)
        eps = 0.001
        return ((r[0] + eps) / s, (r[1] + eps) / s,
                (r[2] - eps) / s, (r[3] - eps) / s)


def parse_color(c):
    """'#rrggbb' or [r,g,b] -> (r,g,b) ints 0..255."""
    if isinstance(c, (list, tuple)):
        return (int(c[0]) & 255, int(c[1]) & 255, int(c[2]) & 255)
    if not isinstance(c, str) or not c.startswith("#"):
        raise ValueError("bad colour %r: use #rrggbb" % (c,))
    h = c[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError("bad colour %r: use #rrggbb" % (c,))
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def shade(c, f):
    """Multiply a colour by a light factor with clamping."""
    r = int(c[0] * f)
    g = int(c[1] * f)
    b = int(c[2] * f)
    return (0 if r < 0 else (255 if r > 255 else r),
            0 if g < 0 else (255 if g > 255 else g),
            0 if b < 0 else (255 if b > 255 else b))


def mix(a, b, t):
    if t <= 0.0:
        return a
    if t >= 1.0:
        return b
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def distance(a, b):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    dz = a[2] - b[2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)
