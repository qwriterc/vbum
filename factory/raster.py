"""Software rasteriser: z-buffer, nearest-neighbour textures, per-face lighting.

Pure standard library. Works on a flat RGB bytearray plus a float depth buffer.
"""

import math
from array import array

from . import mathutil as mu


class Target:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.rgb = bytearray(width * height * 3)
        self.zbuf = array('f', bytes(4 * width * height))
        self.zeros = array('f', bytes(4 * width * height))

    def clear(self, background):
        self.rgb[:] = background
        self.zbuf[:] = self.zeros

    def png(self):
        return png_bytes(self.w, self.h, self.rgb)


def make_sky(width, height, top, horizon, bottom, star_dirs, sun_dir, sun_color, sun_size=0.02):
    """Return a full frame of sky rows (list of bytes per row is rebuilt cheaply)."""
    rows = []
    for y in range(height):
        t = y / float(height - 1) if height > 1 else 0.0
        if t < 0.5:
            k = t / 0.5
            c = (int(top[0] + (horizon[0] - top[0]) * k),
                 int(top[1] + (horizon[1] - top[1]) * k),
                 int(top[2] + (horizon[2] - top[2]) * k))
        else:
            k = (t - 0.5) / 0.5
            c = (int(horizon[0] + (bottom[0] - horizon[0]) * k),
                 int(horizon[1] + (bottom[1] - horizon[1]) * k),
                 int(horizon[2] + (bottom[2] - horizon[2]) * k))
        rows.append(bytes(c) * width)
    return rows


def project(mvp, p, width, height):
    """Return (sx, sy, invw) or None when behind the camera."""
    x, y, z = p
    cx = mvp[0] * x + mvp[1] * y + mvp[2] * z + mvp[3]
    cy = mvp[4] * x + mvp[5] * y + mvp[6] * z + mvp[7]
    cw = mvp[12] * x + mvp[13] * y + mvp[14] * z + mvp[15]
    if cw <= 1e-6:
        return None
    sx = (cx / cw * 0.5 + 0.5) * width
    sy = (0.5 - cy / cw * 0.5) * height
    return (sx, sy, 1.0 / cw, cw)


def draw_triangle(tgt, ax, ay, az, bx, by, bz, cx, cy, cz,
                  ua, va, ub, vb, uc, vc, tex, tex_w, tex_h,
                  light, fog_color, fog_t, flat=None, blend=0.0):
    """Rasterise one screen-space triangle. z is inverse w (bigger is closer)."""
    width = tgt.w
    height = tgt.h
    minx = int(math.floor(min(ax, bx, cx)))
    maxx = int(math.ceil(max(ax, bx, cx)))
    miny = int(math.floor(min(ay, by, cy)))
    maxy = int(math.ceil(max(ay, by, cy)))
    if minx < 0:
        minx = 0
    if miny < 0:
        miny = 0
    if maxx > width - 1:
        maxx = width - 1
    if maxy > height - 1:
        maxy = height - 1
    if minx > maxx or miny > maxy:
        return

    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if -1e-9 < area < 1e-9:
        return
    inv_area = 1.0 / area

    # barycentric gradients for lambda of A and B
    d0dx = (by - cy) * inv_area
    d0dy = (cx - bx) * inv_area
    d1dx = (cy - ay) * inv_area
    d1dy = (ax - cx) * inv_area

    px = minx + 0.5
    py = miny + 0.5
    l0_row = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) * inv_area
    l1_row = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) * inv_area

    rgb = tgt.rgb
    zb = tgt.zbuf
    fog_r, fog_g, fog_b = fog_color
    fog_t = 0.0 if fog_t < 0.0 else (1.0 if fog_t > 1.0 else fog_t)
    keep = 1.0 - fog_t

    if flat is not None:
        if blend > 0.0:
            k = 1.0 - blend
            if k < 0.0:
                k = 0.0
            for y in range(miny, maxy + 1):
                l0 = l0_row
                l1 = l1_row
                row = y * width
                for x in range(minx, maxx + 1):
                    l2 = 1.0 - l0 - l1
                    if l0 >= 0.0 and l1 >= 0.0 and l2 >= 0.0:
                        z = l0 * az + l1 * bz + l2 * cz
                        i = row + x
                        if z > zb[i]:
                            zb[i] = z
                            o = i * 3
                            rgb[o] = int(rgb[o] * k)
                            rgb[o + 1] = int(rgb[o + 1] * k)
                            rgb[o + 2] = int(rgb[o + 2] * k)
                    l0 += d0dx
                    l1 += d1dx
                l0_row += d0dy
                l1_row += d1dy
            return
        r = int(flat[0] * light)
        g = int(flat[1] * light)
        b = int(flat[2] * light)
        r = 255 if r > 255 else (0 if r < 0 else r)
        g = 255 if g > 255 else (0 if g < 0 else g)
        b = 255 if b > 255 else (0 if b < 0 else b)
        if fog_t > 0.0:
            r = int(r * keep + fog_r * fog_t)
            g = int(g * keep + fog_g * fog_t)
            b = int(b * keep + fog_b * fog_t)
        for y in range(miny, maxy + 1):
            l0 = l0_row
            l1 = l1_row
            row = y * width
            for x in range(minx, maxx + 1):
                l2 = 1.0 - l0 - l1
                if l0 >= 0.0 and l1 >= 0.0 and l2 >= 0.0:
                    z = l0 * az + l1 * bz + l2 * cz
                    i = row + x
                    if z > zb[i]:
                        zb[i] = z
                        o = i * 3
                        rgb[o] = r
                        rgb[o + 1] = g
                        rgb[o + 2] = b
                l0 += d0dx
                l1 += d1dx
            l0_row += d0dy
            l1_row += d1dy
        return

    tdata = tex
    tw = tex_w
    th = tex_h
    uwa = ua * az
    vwa = va * az
    uwb = ub * bz
    vwb = vb * bz
    uwc = uc * cz
    vwc = vc * cz
    for y in range(miny, maxy + 1):
        l0 = l0_row
        l1 = l1_row
        row = y * width
        # stop once the scanline is past the triangle, saves work on thin triangles
        for x in range(minx, maxx + 1):
            l2 = 1.0 - l0 - l1
            if l0 >= 0.0 and l1 >= 0.0 and l2 >= 0.0:
                z = l0 * az + l1 * bz + l2 * cz
                i = row + x
                if z > zb[i]:
                    zb[i] = z
                    inv = 1.0 / z
                    u = (l0 * uwa + l1 * uwb + l2 * uwc) * inv
                    v = (l0 * vwa + l1 * vwb + l2 * vwc) * inv
                    tx = int(u * tw)
                    ty = int(v * th)
                    if tx < 0:
                        tx = 0
                    elif tx >= tw:
                        tx = tw - 1
                    if ty < 0:
                        ty = 0
                    elif ty >= th:
                        ty = th - 1
                    t = (ty * tw + tx) * 3
                    r = int(tdata[t] * light)
                    g = int(tdata[t + 1] * light)
                    b = int(tdata[t + 2] * light)
                    if fog_t > 0.0:
                        r = int(r * keep + fog_r * fog_t)
                        g = int(g * keep + fog_g * fog_t)
                        b = int(b * keep + fog_b * fog_t)
                    if r > 255:
                        r = 255
                    if g > 255:
                        g = 255
                    if b > 255:
                        b = 255
                    o = i * 3
                    rgb[o] = r
                    rgb[o + 1] = g
                    rgb[o + 2] = b
            l0 += d0dx
            l1 += d1dx
        l0_row += d0dy
        l1_row += d1dy


def draw_dot(tgt, x, y, color, size=1):
    rgb = tgt.rgb
    w = tgt.w
    for yy in range(int(y), int(y) + size):
        if yy < 0 or yy >= tgt.h:
            continue
        base = yy * w
        for xx in range(int(x), int(x) + size):
            if xx < 0 or xx >= w:
                continue
            o = (base + xx) * 3
            rgb[o] = color[0]
            rgb[o + 1] = color[1]
            rgb[o + 2] = color[2]


def draw_disc(tgt, cx, cy, radius, color):
    rgb = tgt.rgb
    w = tgt.w
    h = tgt.h
    r2 = radius * radius
    y0 = max(0, int(cy - radius))
    y1 = min(h - 1, int(cy + radius))
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cy
        span = r2 - dy * dy
        if span <= 0:
            continue
        dx = math.sqrt(span)
        x0 = max(0, int(cx - dx))
        x1 = min(w - 1, int(cx + dx))
        if x0 > x1:
            continue
        base = (y * w + x0) * 3
        rgb[base:base + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def draw_triangle_shadow(tgt, ax, ay, az, bx, by, bz, cx, cy, cz,
                         ua, va, ub, vb, uc, vc, tex, tex_w, strength):
    """Rasterise a soft shadow: darkens the existing ground by the blob texture."""
    width = tgt.w
    height = tgt.h
    minx = max(0, int(math.floor(min(ax, bx, cx))))
    maxx = min(width - 1, int(math.ceil(max(ax, bx, cx))))
    miny = max(0, int(math.floor(min(ay, by, cy))))
    maxy = min(height - 1, int(math.ceil(max(ay, by, cy))))
    if minx > maxx or miny > maxy:
        return
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if -1e-9 < area < 1e-9:
        return
    inv_area = 1.0 / area
    d0dx = (by - cy) * inv_area
    d0dy = (cx - bx) * inv_area
    d1dx = (cy - ay) * inv_area
    d1dy = (ax - cx) * inv_area
    px = minx + 0.5
    py = miny + 0.5
    l0_row = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) * inv_area
    l1_row = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) * inv_area
    rgb = tgt.rgb
    zb = tgt.zbuf
    uwa = ua * az
    vwa = va * az
    uwb = ub * bz
    vwb = vb * bz
    uwc = uc * cz
    vwc = vc * cz
    for y in range(miny, maxy + 1):
        l0 = l0_row
        l1 = l1_row
        row = y * width
        for x in range(minx, maxx + 1):
            l2 = 1.0 - l0 - l1
            if l0 >= 0.0 and l1 >= 0.0 and l2 >= 0.0:
                z = l0 * az + l1 * bz + l2 * cz
                i = row + x
                if z > zb[i]:
                    inv = 1.0 / z
                    u = (l0 * uwa + l1 * uwb + l2 * uwc) * inv
                    v = (l0 * vwa + l1 * vwb + l2 * vwc) * inv
                    fx = u * tex_w - 0.5
                    fy = v * tex_w - 0.5
                    x0 = int(math.floor(fx))
                    y0 = int(math.floor(fy))
                    fx -= x0
                    fy -= y0
                    x1 = x0 + 1
                    y1 = y0 + 1
                    if x0 < 0:
                        x0 = 0
                    elif x0 > tex_w - 1:
                        x0 = tex_w - 1
                    if y0 < 0:
                        y0 = 0
                    elif y0 > tex_w - 1:
                        y0 = tex_w - 1
                    if x1 < 0:
                        x1 = 0
                    elif x1 > tex_w - 1:
                        x1 = tex_w - 1
                    if y1 < 0:
                        y1 = 0
                    elif y1 > tex_w - 1:
                        y1 = tex_w - 1
                    w00 = (1.0 - fx) * (1.0 - fy)
                    w10 = fx * (1.0 - fy)
                    w01 = (1.0 - fx) * fy
                    w11 = fx * fy
                    a = (tex[(y0 * tex_w + x0) * 3] * w00
                         + tex[(y0 * tex_w + x1) * 3] * w10
                         + tex[(y1 * tex_w + x0) * 3] * w01
                         + tex[(y1 * tex_w + x1) * 3] * w11) / 255.0
                    if a > 0.02:
                        k = 1.0 - a * strength
                        o = i * 3
                        rgb[o] = int(rgb[o] * k)
                        rgb[o + 1] = int(rgb[o + 1] * k)
                        rgb[o + 2] = int(rgb[o + 2] * k)
            l0 += d0dx
            l1 += d1dx
        l0_row += d0dy
        l1_row += d1dy


def png_bytes(width, height, rgb):
    """Encode RGB bytes to PNG using only zlib."""
    import struct
    import zlib

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
