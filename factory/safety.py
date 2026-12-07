"""Safety margins. Every check samples real poses, not just the numbers typed."""

import math

from . import anim
from . import camera as camlib
from . import limits
from . import mathutil as mu
from . import presets

GROUND = 0.0
MARGIN = 1.0 / 16.0  # one model pixel
JOINT_LIMITS = {
    "leg_l": (190.0, 60.0, 45.0),
    "leg_r": (190.0, 60.0, 45.0),
    "arm_l": (190.0, 90.0, 190.0),
    "arm_r": (190.0, 90.0, 190.0),
    "head": (60.0, 80.0, 45.0),
    "body": (45.0, 60.0, 30.0),
}


def actor_boxes(scene, obj, t):
    """World AABBs of every part of one actor at time t (uses its pose)."""
    pose = scene_pose(scene, obj, t)
    mats = anim.bone_matrices(obj.model, pose) if pose else None
    out = []
    for part in obj.model.parts:
        m = obj.matrix if mats is None else mu.mat_mul(obj.matrix, mats[part.bone])
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        for c in part.corners:
            p = mu.transform_point(m, c)
            for i in range(3):
                if p[i] < lo[i]:
                    lo[i] = p[i]
                if p[i] > hi[i]:
                    hi[i] = p[i]
        out.append((part.bone, tuple(lo), tuple(hi)))
    return out


def scene_pose(scene, obj, t):
    data = scene.data
    animation = data.get("animation") or {}
    pose = {}
    for item in animation.get("all") or []:
        if item.get("preset"):
            pose = anim.combine(pose, anim.preset_pose(item["preset"], item.get("params") or {},
                                                       t, scene.duration))
    per = animation.get(obj.name)
    if isinstance(per, dict):
        for item in per.get("presets") or []:
            pose = anim.combine(pose, anim.preset_pose(item.get("preset"), item.get("params") or {},
                                                       t, scene.duration))
        pose = anim.combine(pose, anim.actor_channel_pose(per.get("channels") or {}, t,
                                                          scene.duration, scene.loop))
    return pose


def union(boxes):
    lo = [min(b[1][i] for b in boxes) for i in range(3)]
    hi = [max(b[2][i] for b in boxes) for i in range(3)]
    return (tuple(lo), tuple(hi))


def overlap(a, b, margin=MARGIN):
    for i in range(3):
        if a[1][i] + margin <= b[0][i] or b[1][i] + margin <= a[0][i]:
            return False
    return True


def prop_boxes(scene):
    out = []
    for p in scene.props:
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for part in p.model.parts:
            for c in part.corners:
                q = mu.transform_point(p.matrix, c)
                for i in range(3):
                    lo[i] = min(lo[i], q[i])
                    hi[i] = max(hi[i], q[i])
        out.append((p.name, tuple(lo), tuple(hi), p.collide))
    return out


def _animation_keys(data):
    """Every way a scene can carry motion: presets, the "all" list and channels."""
    return limits.animation_keys(data)


def _motion_present(scene, data, report, level):
    """A scene with no keys at all is a still image with a moving camera."""
    if _animation_keys(data):
        return False
    say = report.error if level == "strict" else report.warn
    say("no_motion", ".animation",
        "no animation keys: the actors stand still and only the camera moves",
        "لا مفاتيح حركة: الممثلون ساكنون ولا تتحرك إلا الكاميرا")
    return False


def _scene_richness(scene, data, report, level):
    """One actor on an empty stage leaves most of the frame empty."""
    if scene.props or len(scene.actors) > 1:
        return False
    say = report.error if level == "strict" else report.warn
    say("empty_scene", ".world.props",
        "no props and only one actor: most of the frame is empty",
        "لا عناصر خلفية وممثل واحد فقط: معظم الإطار فارغ")
    return False


def run(scene, data, report):
    """Run every check. Returns True when an auto-fix changed the scene data."""
    level = (data.get("meta") or {}).get("safety", "normal")
    frames = scene.frame_count()
    n = max(6, min(frames, 48))
    times = [scene.duration * i / float(n) for i in range(n)]
    report.checks_run = 20

    changed = False
    changed |= _motion_present(scene, data, report, level)
    changed |= _scene_richness(scene, data, report, level)
    changed |= _ground_and_float(scene, data, report, level, times)
    changed |= _prop_ground(scene, data, report, level)
    changed |= _scale_sanity(scene, data, report, level)
    changed |= _world_bounds(scene, data, report, level)
    changed |= _joint_limits(scene, data, report, level)
    changed |= _key_speed(scene, data, report, level)
    changed |= _timing(scene, data, report, level)
    changed |= _loop_closure(scene, data, report, level)

    # frames after the poses above were fixed
    boxes_by_time = {}
    for t in times:
        boxes_by_time[t] = [union(actor_boxes(scene, a, t)) for a in scene.actors]
    changed |= _actor_overlap(scene, data, report, level, times, boxes_by_time)
    changed |= _actor_prop_overlap(scene, data, report, level, times)
    changed |= _frame_fit(scene, data, report, level, times)
    changed |= _props_in_frame(scene, data, report, level, times)
    changed |= _camera_checks(scene, data, report, level, times)
    changed |= _occlusion(scene, data, report, level, times)
    changed |= _continuity(scene, data, report, level, times)
    changed |= _foot_slide(scene, data, report, level)
    changed |= _atlas(scene, data, report, level)
    if changed:
        _sync(data, scene)
    return changed


def _sync(data, scene):
    """Write the positions the fixes produced back into the scene data."""
    actors = data.get("actors") or []
    for i, a in enumerate(scene.actors):
        if i < len(actors) and isinstance(actors[i], dict):
            actors[i]["at"] = [round(a.at[0], 4), round(a.at[1], 4), round(a.at[2], 4)]
    props = (data.get("world") or {}).get("props") or []
    for i, p in enumerate(scene.props):
        if i < len(props) and isinstance(props[i], dict):
            props[i]["at"] = [round(p.at[0], 4), round(p.at[1], 4), round(p.at[2], 4)]





# ------------------------------------------------------------------ checks
def _ground_and_float(scene, data, report, level, times):
    changed = False
    for a in scene.actors:
        lo, hi = union(actor_boxes(scene, a, 0.0))
        feet = lo[1]
        if feet < -0.02:
            sink = -feet
            if level == "strict" and sink > 0.25:
                report.error("sink", ".actors", "actor %r sinks %.2f blocks into the floor"
                             % (a.name, sink), "الشخصية %r تغرق %.2f في الأرض" % (a.name, sink))
                continue
            a.at = (a.at[0], a.at[1] + sink, a.at[2])
            a.matrix[7] += sink
            report.fix("sink", ".actors.%s.at" % a.name,
                       "actor %r lifted %.3f blocks onto the floor" % (a.name, sink),
                       "رُفعت الشخصية %r بمقدار %.3f لتلامس الأرض" % (a.name, sink))
            changed = True
        elif feet > 0.25:
            a.at = (a.at[0], a.at[1] - feet, a.at[2])
            a.matrix[7] -= feet
            report.fix("float", ".actors.%s.at" % a.name,
                       "actor %r dropped %.3f blocks to the floor" % (a.name, feet),
                       "أُنزلت الشخصية %r بمقدار %.3f لملامسة الأرض" % (a.name, feet))
            changed = True
    return changed


def _prop_ground(scene, data, report, level):
    changed = False
    boxes = prop_boxes(scene)
    for p, (name, lo, hi, _collide) in zip(scene.props, boxes):
        if True:
            if lo[1] > 0.25:
                p.matrix[7] -= lo[1]
                p.at = (p.at[0], p.at[1] - lo[1], p.at[2])
                report.fix("prop_float", ".world.props",
                           "prop %r dropped %.2f blocks onto the floor" % (p.name, lo[1]),
                           "أُنزل العنصر %r بمقدار %.2f ليستقر على الأرض" % (p.name, lo[1]))
                changed = True
            elif lo[1] < -0.05:
                p.matrix[7] += -lo[1]
                p.at = (p.at[0], p.at[1] + -lo[1], p.at[2])
                report.fix("prop_sink", ".world.props",
                           "prop %r raised %.2f blocks out of the floor" % (p.name, -lo[1]),
                           "رُفع العنصر %r بمقدار %.2f خارج الأرض" % (p.name, -lo[1]))
                changed = True
            break
    return changed


def _scale_sanity(scene, data, report, level):
    for a in scene.actors:
        h = a.model.height_blocks() * a.scale
        if a.scale > 6:
            report.error("scale", ".actors", "actor %r scale %.1f is far too large" % (a.name, a.scale),
                         "حجم الشخصية %r %.1f أكبر من المعقول" % (a.name, a.scale))
        elif h < 0.5:
            report.warn("scale", ".actors", "actor %r is only %.2f blocks tall" % (a.name, h),
                        "الشخصية %r طولها %.2f فقط" % (a.name, h))
    return False


def _world_bounds(scene, data, report, level):
    size = float((data.get("world", {}).get("ground") or {}).get("size", 40))
    far = max(max(abs(a.at[0]), abs(a.at[2])) for a in scene.actors) if scene.actors else 0
    if far > size * 0.9:
        data["world"].setdefault("ground", {})["size"] = round(far * 1.25, 2)
        report.fix("ground_bounds", ".world.ground.size",
                   "floor widened to %.1f so the actor is not on the edge" % (far * 1.25),
                   "وُسِّعت الأرضية إلى %.1f كي لا تقف الشخصية على الحافة" % (far * 1.25))
        return True
    return False


def _joint_limits(scene, data, report, level):
    changed = False
    anim_data = data.get("animation") or {}
    for key, val in anim_data.items():
        if key == "all" or not isinstance(val, dict):
            continue
        for bone, chans in list((val.get("channels") or {}).items()):
            limit = JOINT_LIMITS.get(bone)
            if not limit or not isinstance(chans, dict):
                continue
            keys = chans.get("rotation") or []
            for k in keys:
                v = k.get("v") or [0, 0, 0]
                for i in range(3):
                    if abs(v[i]) > limit[i]:
                        report.fix("joint_limit", ".animation.%s.%s" % (key, bone),
                                   "bone %r rotated %.0f degrees on axis %d, clamped to %.0f"
                                   % (bone, v[i], i, limit[i]),
                                   "قُصَّ دوران العظم %r من %.0f إلى %.0f درجة" % (bone, v[i], limit[i]))
                        v[i] = limit[i] if v[i] > 0 else -limit[i]
                        changed = True
    # preset amplitudes beyond the joint range
    for item in anim_data.get("all") or []:
        name = item.get("preset")
        params = item.get("params") or {}
        amp = params.get("amp") or params.get("lift")
        if amp is not None and name in ("run_cycle", "walk_cycle", "swing", "wave"):
            cap = 80.0 if name in ("run_cycle", "walk_cycle") else 170.0
            if abs(float(amp)) > cap:
                params["amp"] = cap
                report.fix("joint_limit", ".animation.all",
                           "motion %r amplitude %.0f clamped to %.0f" % (name, amp, cap),
                           "قُصَّت سعة الحركة %r إلى %.0f" % (name, cap))
                changed = True
    return changed


def _key_speed(scene, data, report, level):
    changed = False
    for key, val in (data.get("animation") or {}).items():
        if key == "all" or not isinstance(val, dict):
            continue
        for bone, chans in (val.get("channels") or {}).items():
            if not isinstance(chans, dict):
                continue
            keys = chans.get("rotation") or []
            for i in range(1, len(keys)):
                dt = float(keys[i].get("t", 0)) - float(keys[i - 1].get("t", 0))
                if dt <= 1e-6:
                    report.error("key_speed", ".animation.%s.%s" % (key, bone),
                                 "two keys share the same time, motion is undefined",
                                 "مفتاحان في اللحظة نفسها، الحركة غير معرّفة")
                    continue
                a = keys[i - 1].get("v") or [0, 0, 0]
                b = keys[i].get("v") or [0, 0, 0]
                delta = max(abs(b[j] - a[j]) for j in range(3))
                if delta / dt > 720.0:
                    allowed = 720.0 * dt
                    ratio = allowed / delta
                    keys[i]["v"] = [a[j] + (b[j] - a[j]) * ratio for j in range(3)]
                    report.fix("key_speed", ".animation.%s.%s" % (key, bone),
                               "%.0f degrees in %.3fs is too fast, value eased to %.0f"
                               % (delta, dt, allowed),
                               "حركة %.0f درجة في %.3f ثانية سريعة جدًا، خُفِّفت إلى %.0f"
                               % (delta, dt, allowed))
                    changed = True
    return changed


def _timing(scene, data, report, level):
    shots = data.get("shots") or []
    for i in range(1, len(shots)):
        gap = float(shots[i].get("t", 0)) - float(shots[i - 1].get("t", 0))
        if gap < 0.4:
            report.error("shot_gap", ".shots[%d]" % i,
                         "two preview stills are %.2fs apart (minimum 0.4s)" % gap,
                         "لقطتا معاينة متقاربتان بـ %.2f ثانية (الحد 0.4)" % gap)
    return False


def _loop_closure(scene, data, report, level):
    if not scene.loop:
        return False
    changed = False
    for key, val in (data.get("animation") or {}).items():
        if key == "all" or not isinstance(val, dict):
            continue
        for bone, chans in (val.get("channels") or {}).items():
            if not isinstance(chans, dict):
                continue
            for chan in ("rotation", "position"):
                keys = chans.get(chan) or []
                if len(keys) < 2:
                    continue
                a = keys[0].get("v") or [0, 0, 0]
                b = keys[-1].get("v") or [0, 0, 0]
                if max(abs(b[j] - a[j]) for j in range(3)) > 5.0:
                    keys[-1]["v"] = list(a)
                    report.fix("loop_closure", ".animation.%s.%s" % (key, bone),
                               "last key of %r did not return to the first, aligned for a clean loop"
                               % bone, "وُضِع آخر مفتاح للعظم %r على قيمة البداية ليكتمل التكرار" % bone)
                    changed = True
    return changed


def _actor_overlap(scene, data, report, level, times, boxes):
    actors = scene.actors
    if len(actors) < 2:
        return False
    changed = False
    for i in range(len(actors)):
        for j in range(i + 1, len(actors)):
            worst = 0.0
            for t in times:
                a = boxes[t][i]
                b = boxes[t][j]
                if overlap(a, b):
                    pen = min(min(a[1][k], b[1][k]) - max(a[0][k], b[0][k]) for k in range(3))
                    worst = max(worst, pen)
            if worst > 0:
                if level == "strict":
                    report.error("actor_overlap", ".actors",
                                 "actors %r and %r intersect by %.2f blocks"
                                 % (actors[i].name, actors[j].name, worst),
                                 "الشخصيتان %r و%r تتقاطعان بـ %.2f" % (actors[i].name, actors[j].name, worst))
                else:
                    dx = actors[j].at[0] - actors[i].at[0]
                    dz = actors[j].at[2] - actors[i].at[2]
                    n = math.hypot(dx, dz)
                    if n < 1e-6:
                        dx, dz, n = 1.0, 0.0, 1.0
                    push = (worst + 0.06) / n
                    actors[j].at = (actors[j].at[0] + dx * push, actors[j].at[1], actors[j].at[2] + dz * push)
                    actors[j].matrix[3] += dx * push
                    actors[j].matrix[11] += dz * push
                    report.fix("actor_overlap", ".actors",
                               "actor %r nudged %.2f blocks away from %r"
                               % (actors[j].name, worst + 0.06, actors[i].name),
                               "أُزيحت الشخصية %r بمقدار %.2f عن %r"
                               % (actors[j].name, worst + 0.06, actors[i].name))
                    changed = True
    return changed


def _actor_prop_overlap(scene, data, report, level, times):
    props = [p for p in prop_boxes(scene) if p[3]]
    if not props:
        return False
    seen = set()
    for a in scene.actors:
        for t in times:
            box = union(actor_boxes(scene, a, t))
            for name, lo, hi, _ in props:
                if (a.name, name) in seen:
                    continue
                if overlap(box, (lo, hi)):
                    seen.add((a.name, name))
                    report.warn("actor_prop", ".world.props",
                                "actor %r stands inside prop %r" % (a.name, name),
                                "الشخصية %r تقف داخل العنصر %r" % (a.name, name))
    return False


def _frame_fit(scene, data, report, level, times):
    rd = _renderer(scene, data)
    if rd is None:
        return False
    offenders = 0
    for t in times:
        eye, tgt, fov = rd.path.sample(t)
        mvp, _ = rd.proj_matrix(eye, tgt, fov)
        for a in scene.actors:
            lo, hi = union(actor_boxes(scene, a, t))
            inside = True
            for cx in (lo[0], hi[0]):
                for cy in (lo[1], hi[1]):
                    for cz in (lo[2], hi[2]):
                        p = _project_point(mvp, (cx, cy, cz), rd.width, rd.height)
                        if p is None:
                            inside = False
                            break
                        if p[0] < 0 or p[0] > rd.width or p[1] < 0 or p[1] > rd.height:
                            inside = False
                            break
                    if not inside:
                        break
                if not inside:
                    break
            if not inside:
                offenders += 1
    if offenders:
        if level == "strict":
            report.error("off_frame", ".camera", "actors leave the frame in %d sampled moments"
                         % offenders, "الشخصيات تخرج من الكادر في %d لحظة" % offenders)
        else:
            report.warn("off_frame", ".camera", "actors leave the frame in %d sampled moments"
                        % offenders, "الشخصيات تخرج من الكادر في %d لحظة" % offenders)
    return False


def _project_point(mvp, p, width, height):
    x, y, z = p
    cx = mvp[0] * x + mvp[1] * y + mvp[2] * z + mvp[3]
    cy = mvp[4] * x + mvp[5] * y + mvp[6] * z + mvp[7]
    cw = mvp[12] * x + mvp[13] * y + mvp[14] * z + mvp[15]
    if cw <= 1e-6:
        return None
    return ((cx / cw * 0.5 + 0.5) * width, (0.5 - cy / cw * 0.5) * height)


def _props_in_frame(scene, data, report, level, times):
    """A prop the camera never sees is wasted set dressing or a mis-aimed camera."""
    rd = _renderer(scene, data)
    if rd is None:
        return False
    hidden = []
    for name, lo, hi, _collide in prop_boxes(scene):
        seen = False
        for t in times:
            eye, tgt, fov = rd.path.sample(t)
            mvp, _ = rd.proj_matrix(eye, tgt, fov)
            pts = []
            for cx in (lo[0], hi[0]):
                for cy in (lo[1], hi[1]):
                    for cz in (lo[2], hi[2]):
                        p = _project_point(mvp, (cx, cy, cz), rd.width, rd.height)
                        if p is None:
                            continue
                        pts.append(p)
                        if 0.0 <= p[0] <= rd.width and 0.0 <= p[1] <= rd.height:
                            seen = True
                            break
                    if seen:
                        break
                if seen:
                    break
            if not seen and len(pts) >= 4:
                x0 = min(p[0] for p in pts)
                x1 = max(p[0] for p in pts)
                y0 = min(p[1] for p in pts)
                y1 = max(p[1] for p in pts)
                if x1 >= 0.0 and x0 <= rd.width and y1 >= 0.0 and y0 <= rd.height:
                    seen = True
            if seen:
                break
        if not seen:
            hidden.append(name)
    if hidden:
        say = report.error if level == "strict" else report.warn
        say("prop_off_frame", ".world.props",
            "never in the frame: %s" % ", ".join(hidden),
            "لا تظهر في الكادر إطلاقًا: %s" % "، ".join(hidden))
    return False


def _camera_checks(scene, data, report, level, times):
    rd = _renderer(scene, data)
    if rd is None:
        return False
    changed = False
    min_dist = float((data.get("camera") or {}).get("fov", 45))
    for t in times:
        eye, tgt, fov = rd.path.sample(t)
        if eye[1] < 0.05:
            report.error("camera_below", ".camera", "camera dips below the floor at %.2fs" % t,
                         "الكاميرا تهبط تحت الأرض عند %.2f" % t)
        for a in scene.actors:
            lo, hi = union(actor_boxes(scene, a, t))
            if overlap(((eye[0] - 0.12, eye[1] - 0.12, eye[2] - 0.12),
                        (eye[0] + 0.12, eye[1] + 0.12, eye[2] + 0.12)), (lo, hi)):
                report.error("camera_inside", ".camera",
                             "camera is inside actor %r at %.2fs" % (a.name, t),
                             "الكاميرا داخل الشخصية %r عند %.2f" % (a.name, t))
    # too far: the subject must stay readable
    a = scene.primary()
    if a is not None:
        eye, tgt, fov = rd.path.sample(scene.duration * 0.5)
        mvp, _ = rd.proj_matrix(eye, tgt, fov)
        lo, hi = union(actor_boxes(scene, a, scene.duration * 0.5))
        top = _project_point(mvp, (lo[0], hi[1], lo[2]), rd.width, rd.height)
        bot = _project_point(mvp, (lo[0], lo[1], lo[2]), rd.width, rd.height)
        if top and bot:
            frac = abs(bot[1] - top[1]) / float(rd.height)
            if frac < 0.15:
                report.error("camera_far", ".camera",
                             "subject fills only %.0f%% of the frame height (minimum 15%%)" % (frac * 100),
                             "الشخصية تشغل %.0f%% من ارتفاع الكادر فقط (الحد الأدنى 15%%)" % (frac * 100))
    return changed


def _occlusion(scene, data, report, level, times):
    rd = _renderer(scene, data)
    if rd is None:
        return False
    props = [p for p in prop_boxes(scene) if p[3]]
    if not props:
        return False
    primary = scene.primary()
    if primary is None:
        return False
    for t in times[::2]:
        eye, tgt, fov = rd.path.sample(t)
        lo, hi = union(actor_boxes(scene, primary, t))
        c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
        for name, plo, phi, _ in props:
            if _segment_hits_box(eye, c, plo, phi):
                report.warn("occlusion", ".world.props",
                            "prop %r stands between the camera and %r at %.2fs" % (name, primary.name, t),
                            "العنصر %r يحجب %r عن الكاميرا عند %.2f" % (name, primary.name, t))
                return False
    return False


def _segment_hits_box(a, b, lo, hi):
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-9:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
            continue
        ta = (lo[i] - a[i]) / d
        tb = (hi[i] - a[i]) / d
        if ta > tb:
            ta, tb = tb, ta
        t0 = max(t0, ta)
        t1 = min(t1, tb)
        if t0 > t1:
            return False
    return t1 > 0.02 and t0 < 0.98


def _continuity(scene, data, report, level, times):
    for a in scene.actors:
        prev = None
        for t in times:
            lo, hi = union(actor_boxes(scene, a, t))
            c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)
            if prev is not None:
                jump = math.sqrt(sum((c[i] - prev[i]) ** 2 for i in range(3)))
                if jump > 3.0:
                    report.error("continuity", ".animation.%s" % a.name,
                                 "actor %r jumps %.1f blocks in one sampled step" % (a.name, jump),
                                 "الشخصية %r تقفز %.1f كتلة بين إطارين" % (a.name, jump))
                    break
            prev = c
    return False


def _foot_slide(scene, data, report, level):
    anim_data = data.get("animation") or {}
    presets_used = [i.get("preset") for i in anim_data.get("all") or []]
    has_walk = any(p in ("walk_cycle", "run_cycle") for p in presets_used)
    if has_walk:
        return False
    for a in scene.actors:
        per = (anim_data or {}).get(a.name) or {}
        if not isinstance(per, dict):
            continue
        chans = (per.get("channels") or {})
        root = chans.get("root") or {}
        pos = root.get("position") or []
        if not pos:
            continue
        speed = 0.0
        for i in range(1, len(pos)):
            dt = float(pos[i].get("t", 0)) - float(pos[i - 1].get("t", 0))
            if dt <= 0:
                continue
            a1 = pos[i - 1].get("v") or [0, 0, 0]
            b1 = pos[i].get("v") or [0, 0, 0]
            horiz = math.hypot(b1[0] - a1[0], b1[2] - a1[2]) / 16.0 / dt
            speed = max(speed, horiz)
        if speed > 0.6:
            report.warn("foot_slide", ".animation.%s" % a.name,
                        "actor %r slides %.2f blocks per second without a walk cycle"
                        % (a.name, speed),
                        "الشخصية %r تنزلق %.2f كتلة في الثانية دون دورة مشي" % (a.name, speed))
    return False


def _atlas(scene, data, report, level):
    for name, model in scene.models.items():
        definition = (data.get("models") or {}).get(name) or presets.resolve_model(name)
        if not definition:
            continue
        try:
            from .scene import build_model
            build_model(name, definition)
        except Exception as exc:
            report.error("atlas", ".models.%s" % name, str(exc), "مشكلة في الأطلس: %s" % exc)
    return False


class _Cam:
    def __init__(self, scene, data):
        self.width = scene.width
        self.height = scene.height
        self.path = camlib.build_path(scene, data)

    def proj_matrix(self, eye, target, fov):
        aspect = self.width / float(self.height)
        view = mu.mat_look_at(eye, target)
        proj = mu.mat_perspective(fov, aspect, 0.08, 400.0)
        return mu.mat_mul(proj, view), view


def _renderer(scene, data):
    """Camera path for this scene, cached on the scene itself.

    A module-level cache keyed by id(scene) goes stale when the id is reused by
    a later Scene, which silently swaps in another scene's camera.
    """
    cam = getattr(scene, "_safety_cam", None)
    if cam is not None:
        return cam
    try:
        cam = _Cam(scene, data)
    except Exception:
        return None
    scene._safety_cam = cam
    return cam
