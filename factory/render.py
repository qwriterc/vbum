"""Frame composition: sky, ground, props, actors, shadows and text."""

import math
import os

from . import anim
from . import camera as camlib
from . import mathutil as mu
from . import raster
from . import gpu as gpumod
from .texture import mix

NEAR = 0.08
FAR = 400.0
BLOB_SIZE = 64


def _make_blob():
    data = bytearray(BLOB_SIZE * BLOB_SIZE * 3)
    c = (BLOB_SIZE - 1) * 0.5
    for y in range(BLOB_SIZE):
        for x in range(BLOB_SIZE):
            dx = (x - c) / c
            dy = (y - c) / c
            r = math.sqrt(dx * dx + dy * dy)
            a = 1.0 - r
            a = 0.0 if a < 0.0 else (a * a * (3 - 2 * a))
            i = (y * BLOB_SIZE + x) * 3
            v = int(a * 255)
            data[i] = v
            data[i + 1] = v
            data[i + 2] = v
    return data


BLOB = _make_blob()


class Renderer:
    def __init__(self, scene, data, seed=1, gpu=False):
        self.scene = scene
        self.data = data
        self.scene.build()
        self.width = scene.width
        self.height = scene.height
        self.gpu = bool(gpu) and gpumod.available()
        self.ras = gpumod if self.gpu else raster
        self.target = (gpumod.Target(self.width, self.height) if self.gpu
                       else raster.Target(self.width, self.height))
        self.path = camlib.build_path(scene, data)
        self.near = NEAR
        self.far = FAR
        self.stars = self._make_stars(scene.seed)
        self.light_dir = self._light_dir(scene.light)
        self.ambient = float(scene.light.get("ambient", 0.40))
        self.strength = float(scene.light.get("strength", 0.95))
        self.fog_near = float(scene.fog.get("near", 18))
        self.fog_far = float(scene.fog.get("far", 60))
        self._ast_cache = {}

    # ------------------------------------------------------------------ setup
    def _make_stars(self, seed):
        if not self.scene.sky_stars:
            return []
        import random
        rng = random.Random(seed * 7919 + 13)
        out = []
        for _ in range(180):
            az = rng.random() * math.pi * 2
            el = math.radians(8 + rng.random() * 72)
            d = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
            out.append((d, rng.randint(1, 2)))
        return out

    def _light_dir(self, cfg):
        az = math.radians(float(cfg.get("azimuth", 135)))
        el = math.radians(float(cfg.get("elevation", 55)))
        # direction towards the light
        return (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))

    # ------------------------------------------------------------------ frame
    def proj_matrix(self, eye, target, fov):
        aspect = self.width / float(self.height)
        view = mu.mat_look_at(eye, target)
        proj = mu.mat_perspective(fov, aspect, self.near, self.far)
        return mu.mat_mul(proj, view), view

    def sky_rows(self, eye, target):
        hx = target[0] - eye[0]
        hz = target[2] - eye[2]
        fwd = (hx, 0.0, hz)
        n = math.hypot(hx, hz)
        fwd = (hx / n if n > 1e-6 else 0.0, 0.0, hz / n if n > 1e-6 else 1.0)
        far_pt = (eye[0] + fwd[0] * 1000, eye[1], eye[2] + fwd[2] * 1000)
        mvp, _ = self.proj_matrix(eye, target, self.path.fov)
        p = raster.project(mvp, far_pt, self.width, self.height)
        hz_row = (self.height * 0.5) if p is None else mu.clamp(p[1], -self.height, 2 * self.height)
        top, horizon, bottom = self.scene.sky_colors
        rows = []
        for y in range(self.height):
            k = (y - hz_row) / max(1.0, float(self.height))
            if k < 0:
                t = mu.clamp(0.5 + k * 0.9, 0.0, 0.5) / 0.5
                c = mix(top, horizon, t)
            else:
                t = mu.clamp(k * 2.2, 0.0, 1.0)
                c = mix(horizon, bottom, t)
            rows.append(bytes(c) * self.width)
        return rows

    def render(self, t, draw_text=True):
        target = self.target
        scene = self.scene
        eye, tgt, fov = self.path.sample(t)
        self.eye = eye
        rows = self.sky_rows(eye, tgt)
        bg = b"".join(rows)
        target.clear(bg)
        mvp, view = self.proj_matrix(eye, tgt, fov)

        self._draw_celestial(view, mvp)
        self._draw_ground(view, mvp, eye)
        for obj in scene.props:
            self._draw_obj(obj, view, mvp, eye, t, pose=None)
        for obj in scene.actors:
            pose = self.actor_pose(obj, t)
            self._draw_obj(obj, view, mvp, eye, t, pose=pose)
        if draw_text:
            if self.gpu and self.data.get("text"):
                out = raster.Target(self.width, self.height)
                out.rgb[:] = target.pixels()
                self._draw_text(t, out)
                return out
            self._draw_text(t)
        return target

    def actor_pose(self, obj, t):
        data = self.data
        animation = data.get("animation") or {}
        pose = {}
        for item in animation.get("all") or []:
            name = item.get("preset")
            if not name:
                continue
            window = anim.preset_window(item, t, self.scene.duration)
            if window is None:
                continue
            pose = anim.combine(pose, anim.preset_pose(name, item.get("params") or {},
                                                       window[0], window[1]))
        per_actor = animation.get(obj.name) or {}
        if isinstance(per_actor, dict):
            for item in per_actor.get("presets") or []:
                window = anim.preset_window(item, t, self.scene.duration)
                if window is None:
                    continue
                pose = anim.combine(pose, anim.preset_pose(item.get("preset"), item.get("params") or {},
                                                           window[0], window[1]))
            chans = anim.actor_channel_pose(per_actor.get("channels") or {},
                                            t, self.scene.duration, self.scene.loop)
            return anim.combine(pose, chans)
        return pose

    # ------------------------------------------------------------------- parts
    def _draw_obj(self, obj, view, mvp, eye, t, pose):
        model = obj.model
        if pose:
            mats = anim.bone_matrices(model, pose)
        else:
            mats = None
        if obj.shadow and obj.kind == "actor":
            self._draw_shadow(obj, view, mvp, eye)
        atlas = model.atlas
        tex = atlas.data
        tw = atlas.size
        light = self.light_dir
        amb = self.ambient
        st = self.strength
        for part in model.parts:
            mw = obj.matrix if mats is None else mu.mat_mul(obj.matrix, mats[part.bone])
            # world corners
            wc = [mu.transform_point(mw, c) for c in part.corners]
            cx = sum(p[0] for p in wc) / 8.0
            cy = sum(p[1] for p in wc) / 8.0
            cz = sum(p[2] for p in wc) / 8.0
            to_eye = (eye[0] - cx, eye[1] - cy, eye[2] - cz)
            dist = math.sqrt(to_eye[0] ** 2 + to_eye[1] ** 2 + to_eye[2] ** 2)
            if dist > self.far:
                continue
            for face in part.faces:
                i0, i1, i2, i3, u0, v0, u1, v1, nx, ny, nz = face
                n = mu.transform_dir(mw, (nx, ny, nz))
                ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
                n = (n[0] / ln, n[1] / ln, n[2] / ln)
                if n[0] * to_eye[0] + n[1] * to_eye[1] + n[2] * to_eye[2] <= 0.0:
                    continue
                lam = max(0.0, n[0] * light[0] + n[1] * light[1] + n[2] * light[2])
                shade = amb + st * lam
                fog = self._fog(dist)
                quad = [wc[i0], wc[i1], wc[i2], wc[i3]]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                self._raster_quad(quad, uvs, view, mvp, tex, tw, shade, fog)

    def _draw_shadow(self, obj, view, mvp, eye):
        model = obj.model
        w = model.height_blocks() * obj.scale * 0.55
        if w <= 0:
            return
        x, y, z = obj.at
        y = max(y, 0.0) + 0.02
        quad = [(x - w, y, z - w), (x + w, y, z - w), (x + w, y, z + w), (x - w, y, z + w)]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        scr = self._screen_poly(quad, uvs, view)
        if not scr:
            return
        tex = BLOB
        for i in range(1, len(scr) - 1):
            a, b, c = scr[0], scr[i], scr[i + 1]
            self.ras.draw_triangle_shadow(self.target, a[0], a[1], a[2], b[0], b[1], b[2],
                                        c[0], c[1], c[2], a[3], a[4], b[3], b[4], c[3], c[4],
                                        tex, BLOB_SIZE, 0.55)

    def _screen_poly(self, quad, uvs, view):
        pts = []
        for p in quad:
            vx = view[0] * p[0] + view[1] * p[1] + view[2] * p[2] + view[3]
            vy = view[4] * p[0] + view[5] * p[1] + view[6] * p[2] + view[7]
            vz = view[8] * p[0] + view[9] * p[1] + view[10] * p[2] + view[11]
            pts.append((vx, vy, vz))
        poly = self._clip_near(pts)
        if len(poly) < 3:
            return None
        uv_poly = self._clip_uv(pts, uvs) if uvs is not None else None
        f = 1.0 / math.tan(math.radians(self.path.fov) * 0.5)
        aspect = self.width / float(self.height)
        out = []
        for i, (vx, vy, vz) in enumerate(poly):
            w = -vz
            if w <= self.near * 0.5:
                return None
            sx = ((vx * f / aspect) / w * 0.5 + 0.5) * self.width
            sy = (0.5 - (vy * f) / w * 0.5) * self.height
            u, v = uv_poly[i] if uv_poly is not None else (0.0, 0.0)
            out.append((sx, sy, 1.0 / w, u, v))
        return out

    def _fog(self, dist):
        if self.fog_far <= self.fog_near:
            return 0.0
        return mu.clamp((dist - self.fog_near) / (self.fog_far - self.fog_near), 0.0, 1.0)

    def _raster_quad(self, quad, uvs, view, mvp, tex, tex_w, shade, fog,
                     shadow_strength=0.0, flat_color=None):
        pts = []
        for p in quad:
            vx = view[0] * p[0] + view[1] * p[1] + view[2] * p[2] + view[3]
            vy = view[4] * p[0] + view[5] * p[1] + view[6] * p[2] + view[7]
            vz = view[8] * p[0] + view[9] * p[1] + view[10] * p[2] + view[11]
            pts.append((vx, vy, vz))
        poly = self._clip_near(pts)
        if len(poly) < 3:
            return
        fov = self.path.fov
        f = 1.0 / math.tan(math.radians(fov) * 0.5)
        aspect = self.width / float(self.height)
        scr = []
        if uvs is not None:
            # uvs follow the original quad order; clipping keeps order for convex quads
            uv_poly = self._clip_uv(pts, uvs)
        else:
            uv_poly = None
        for i, (vx, vy, vz) in enumerate(poly):
            w = -vz
            if w <= self.near * 0.5:
                return
            ndx = vx * f / aspect
            ndy = vy * f
            sx = (ndx / w * 0.5 + 0.5) * self.width
            sy = (0.5 - ndy / w * 0.5) * self.height
            u = 0.0
            v = 0.0
            if uv_poly is not None:
                u, v = uv_poly[i]
            scr.append((sx, sy, 1.0 / w, u, v))
        fog_t = fog
        fog_c = self.scene.fog_color
        if shadow_strength > 0.0:
            for i in range(1, len(scr) - 1):
                a, b, c2 = scr[0], scr[i], scr[i + 1]
                self.ras.draw_triangle(self.target, a[0], a[1], a[2], b[0], b[1], b[2], c2[0], c2[1], c2[2],
                                     0, 0, 0, 0, 0, 0, None, 1, 1, 1.0, fog_c, 0.0,
                                     flat=(0, 0, 0), blend=shadow_strength)
            return
        if tex is None:
            col = flat_color if flat_color is not None else (255, 255, 255)
            for i in range(1, len(scr) - 1):
                a, b, c2 = scr[0], scr[i], scr[i + 1]
                self.ras.draw_triangle(self.target, a[0], a[1], a[2], b[0], b[1], b[2], c2[0], c2[1], c2[2],
                                     0, 0, 0, 0, 0, 0, None, 1, 1, shade, fog_c, fog_t,
                                     flat=col)
            return
        for i in range(1, len(scr) - 1):
            a, b, c2 = scr[0], scr[i], scr[i + 1]
            self.ras.draw_triangle(self.target, a[0], a[1], a[2], b[0], b[1], b[2], c2[0], c2[1], c2[2],
                                 a[3], a[4], b[3], b[4], c2[3], c2[4], tex, tex_w, tex_w,
                                 shade, fog_c, fog_t)

    def _clip_near(self, pts):
        near = -self.near
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ain = a[2] <= near
            bin_ = b[2] <= near
            if ain:
                out.append(a)
            if ain != bin_:
                t = (near - a[2]) / (b[2] - a[2])
                out.append((a[0] + (b[0] - a[0]) * t,
                            a[1] + (b[1] - a[1]) * t,
                            near))
        return out

    def _clip_uv(self, pts, uvs):
        # conservative: reuse the same near-clip interpolation on uv
        near = -self.near
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ua = uvs[i]
            ub = uvs[(i + 1) % n]
            ain = a[2] <= near
            bin_ = b[2] <= near
            if ain:
                out.append(ua)
            if ain != bin_:
                t = (near - a[2]) / (b[2] - a[2])
                out.append((ua[0] + (ub[0] - ua[0]) * t, ua[1] + (ub[1] - ua[1]) * t))
        return out

    # ---------------------------------------------------------------- backdrop
    def _draw_celestial(self, view, mvp):
        sun = self.scene.sky_sun
        eye = self.eye
        if sun:
            col = sun.get("color", "#fff6c8")
            from .texture import parse_color
            c = parse_color(col, self.scene.palette)
            az = math.radians(float(sun.get("azimuth", 120)))
            el = math.radians(float(sun.get("elevation", 48)))
            d = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
            p = raster.project(mvp, (eye[0] + d[0] * 500, eye[1] + d[1] * 500, eye[2] + d[2] * 500),
                               self.width, self.height)
            if p is not None and 0 <= p[0] < self.width and 0 <= p[1] < self.height:
                r = max(3, int(float(sun.get("size", 0.03)) * self.height))
                self.ras.draw_disc(self.target, p[0], p[1], r * 1.6, mix(self.scene.sky_colors[1], c, 0.35))
                self.ras.draw_disc(self.target, p[0], p[1], r, c)
        for d, size in self.stars:
            p = raster.project(mvp, (eye[0] + d[0] * 300, eye[1] + d[1] * 300, eye[2] + d[2] * 300),
                               self.width, self.height)
            if p is not None and 0 <= p[0] < self.width - 1 and 0 <= p[1] < self.height - 1:
                self.ras.draw_dot(self.target, p[0], p[1], (240, 240, 255), size)

    def _draw_ground(self, view, mvp, eye):
        quads = self.scene.ground_quads
        for quad in quads:
            p0, p1, p2, p3, col = quad
            cx = (p0[0] + p2[0]) * 0.5 - eye[0]
            cz = (p0[2] + p2[2]) * 0.5 - eye[2]
            dist = math.sqrt(cx * cx + cz * cz + (eye[1]) ** 2)
            if dist > self.fog_far * 1.6 and self.fog_far > 0:
                continue
            fog = self._fog(dist)
            self._raster_quad([p0, p1, p2, p3], None, view, mvp, None, 0, 1.0, fog, flat_color=col)

    # -------------------------------------------------------------------- text
    def _draw_text(self, t, target=None):
        text = self.data.get("text")
        if not text:
            return
        from .text import draw_text_layer
        draw_text_layer(target or self.target, text, self.width, self.height,
                        self.scene.palette)


# patch raster for ground colour and shadow blend
