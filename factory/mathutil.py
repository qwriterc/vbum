"""Minimal vector / matrix math used by the renderer.

Vectors are 3-tuples. Matrices are 16-element row-major lists.
Axes: +X east, +Y up, north = -Z. A character's front face looks north.
"""

import math


def vec(x, y, z):
    return (x, y, z)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def normalize(a):
    n = length(a)
    if n < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / n, a[1] / n, a[2] / n)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t)


def mat_identity():
    return [1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0]


def mat_mul(a, b):
    out = [0.0] * 16
    for r in range(4):
        ar = r * 4
        for c in range(4):
            out[ar + c] = (a[ar] * b[c] + a[ar + 1] * b[4 + c] +
                           a[ar + 2] * b[8 + c] + a[ar + 3] * b[12 + c])
    return out


def mat_translate(x, y, z):
    m = mat_identity()
    m[3] = x
    m[7] = y
    m[11] = z
    return m


def mat_scale(x, y, z):
    m = mat_identity()
    m[0] = x
    m[5] = y
    m[10] = z
    return m


def mat_rot_x(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [1.0, 0.0, 0.0, 0.0,
            0.0, c, -s, 0.0,
            0.0, s, c, 0.0,
            0.0, 0.0, 0.0, 1.0]


def mat_rot_y(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [c, 0.0, s, 0.0,
            0.0, 1.0, 0.0, 0.0,
            -s, 0.0, c, 0.0,
            0.0, 0.0, 0.0, 1.0]


def mat_rot_z(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [c, -s, 0.0, 0.0,
            s, c, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0]


def mat_from_euler_zyx(rx, ry, rz):
    """Rotation order Z then Y then X, Blockbench convention."""
    return mat_mul(mat_rot_x(rx), mat_mul(mat_rot_y(ry), mat_rot_z(rz)))


def mat_about(pivot, m):
    """T(pivot) * m * T(-pivot)."""
    px, py, pz = pivot
    return mat_mul(mat_translate(px, py, pz),
                   mat_mul(m, mat_translate(-px, -py, -pz)))


def transform_point(m, p):
    x, y, z = p
    return (m[0] * x + m[1] * y + m[2] * z + m[3],
            m[4] * x + m[5] * y + m[6] * z + m[7],
            m[8] * x + m[9] * y + m[10] * z + m[11])


def transform_dir(m, p):
    x, y, z = p
    return (m[0] * x + m[1] * y + m[2] * z,
            m[4] * x + m[5] * y + m[6] * z,
            m[8] * x + m[9] * y + m[10] * z)


def mat_look_at(eye, target, up=(0.0, 1.0, 0.0)):
    """Right-handed view matrix looking from eye to target."""
    f = normalize(sub(target, eye))
    s = normalize(cross(f, up))
    if length(s) < 1e-9:
        s = normalize(cross(f, (0.0, 0.0, 1.0)))
    u = cross(s, f)
    return [s[0], s[1], s[2], -dot(s, eye),
            u[0], u[1], u[2], -dot(u, eye),
            -f[0], -f[1], -f[2], dot(f, eye),
            0.0, 0.0, 0.0, 1.0]


def mat_perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    m = [0.0] * 16
    m[0] = f / aspect
    m[5] = f
    m[10] = (far + near) / (near - far)
    m[11] = (2.0 * far * near) / (near - far)
    m[14] = -1.0
    return m


def mat_ortho(l, r, b, t, n, f):
    m = mat_identity()
    m[0] = 2.0 / (r - l)
    m[5] = 2.0 / (t - b)
    m[10] = -2.0 / (f - n)
    m[3] = -(r + l) / (r - l)
    m[7] = -(t + b) / (t - b)
    m[11] = -(f + n) / (f - n)
    return m


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def smoothstep(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease(name, t):
    t = clamp(t, 0.0, 1.0)
    if name == "linear":
        return t
    if name == "smoothstep" or name is None:
        return smoothstep(t)
    if name == "ease_in":
        return t * t
    if name == "ease_out":
        return 1.0 - (1.0 - t) * (1.0 - t)
    return smoothstep(t)


def wrap_degrees(d):
    while d > 180.0:
        d -= 360.0
    while d < -180.0:
        d += 360.0
    return d
