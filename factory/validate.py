"""Structural checks: types, ranges, unknown keys and cross references."""

import os

from . import presets
from .schema import SCHEMA
from .texture import parse_color

MISSING = object()


def _beat_time(report, item, path, duration):
    """A timed preset must sit inside the clip with a positive length."""
    at = item.get("at")
    if at is None:
        return
    at = float(at)
    length = float(item.get("length") or 1.0)
    if at < 0 or at > duration + 1e-6:
        report.error("motion_time", path + ".at",
                     "beat at %.2fs is outside the %.2fs clip" % (at, duration),
                     "حدث عند %.2f ثانية خارج مدة المشهد (%.2f)" % (at, duration))
    elif length <= 0:
        report.error("motion_length", path + ".length",
                     "beat length must be positive",
                     "طول الحدث يجب أن يكون أكبر من صفر")
    elif at + length > duration + 1e-6:
        report.error("motion_time", path + ".length",
                     "beat ends at %.2fs, past the %.2fs clip" % (at + length, duration),
                     "ينتهي الحدث عند %.2f ثانية بعد نهاية المشهد (%.2f)" % (at + length, duration))


def validate(data, raw, report, base_dir="."):
    report.palette = data.get("palette") or {}
    _walk(SCHEMA, data, "", report)
    _semantic(data, raw, report, base_dir)


def _walk(spec, value, path, report):
    t = spec.get("type")
    p = path or "<root>"
    if t == "obj":
        if not isinstance(value, dict):
            report.error("type", p, "expected an object", "المطلوب كائن {}")
            return
        keys = spec.get("keys")
        if keys is None:
            return  # free-form object, nothing declared for its contents
        for k, sub in keys.items():
            if sub.get("req") and value.get(k) in (None, MISSING):
                report.error("required", (p + "." + k) if path else k,
                             "required field is missing",
                             "الحقل مطلوب ولم يُذكر")
                continue
            if k in value and value[k] is not None:
                _walk(sub, value[k], (path + "." + k) if path else k, report)
        extra = spec.get("extra")
        for k, v in value.items():
            if k in keys or v is None:
                continue
            if extra is not None:
                _leaf_or_obj(extra, v, (path + "." + k) if path else k, report)
                continue
            suggestion = presets.closest(k, keys)
            report.error("unknown_key", (p + "." + k) if path else k,
                         "unknown field %r (did you mean %r?)" % (k, suggestion),
                         "حقل غير معروف %r (هل تقصد %r؟)" % (k, suggestion))
        return
    if t == "list":
        if not isinstance(value, list):
            report.error("type", p, "expected a list", "المطلوب قائمة")
            return
        item = spec.get("item")
        for i, v in enumerate(value):
            child = "%s[%d]" % (p, i)
            if item:
                _leaf_or_obj(item, v, child, report)
        return
    if t == "map":
        if not isinstance(value, dict):
            report.error("type", p, "expected an object of named entries", "المطلوب كائن بأسماء")
            return
        of = spec.get("of")
        for k, v in value.items():
            _leaf_or_obj(of, v, "%s.%s" % (p, k), report)
        return
    _leaf(spec, value, p, report)


def _leaf_or_obj(spec, value, path, report):
    if isinstance(spec, str):
        spec = {"type": spec}
    if not isinstance(spec, dict):
        return
    if spec.get("type") == "obj":
        _walk(spec, value, path, report)
    elif spec.get("type") == "map":
        _walk(spec, value, path, report)
    elif spec.get("type") == "list":
        _walk(spec, value, path, report)
    else:
        _leaf(spec, value, path, report)


def _leaf(spec, value, p, report):
    t = spec.get("type")
    if t == "str":
        if not isinstance(value, str):
            report.error("type", p, "expected text", "المطلوب نص")
    elif t == "int":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            report.error("type", p, "expected a whole number", "المطلوب عدد صحيح")
            return
        rng = spec.get("range")
        if rng and not (rng[0] <= value <= rng[1]):
            report.error("range", p, "%r is outside [%s, %s]" % (value, rng[0], rng[1]),
                         "القيمة %r خارج المدى [%s, %s]" % (value, rng[0], rng[1]))
    elif t == "num":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            report.error("type", p, "expected a number", "المطلوب عدد")
            return
        rng = spec.get("range")
        if rng and not (rng[0] <= value <= rng[1]):
            report.error("range", p, "%r is outside [%s, %s]" % (value, rng[0], rng[1]),
                         "القيمة %r خارج المدى [%s, %s]" % (value, rng[0], rng[1]))
    elif t == "bool":
        if not isinstance(value, bool):
            report.error("type", p, "expected true or false", "المطلوب صح أو خطأ")
    elif t == "vec3":
        n = int(t[3:]) if t[3:].isdigit() else 3
        if not isinstance(value, (list, tuple)) or len(value) != n or any(
                isinstance(x, bool) or not isinstance(x, (int, float)) for x in value):
            report.error("type", p, "expected %d numbers" % n, "المطلوب %d أعداد" % n)
    elif t == "color":
        palette = getattr(report, "palette", None)
        try:
            parse_color(value, palette)
        except (ValueError, TypeError, IndexError):
            if palette:
                known = ", ".join(sorted(palette))
                msg = "bad colour %r, use #rrggbb or a palette name (known: %s)" % (value, known)
                msg_ar = "لون غير صالح %r، استعمل #rrggbb أو اسمًا من palette (%s)" % (value, known)
            else:
                msg = "bad colour %r, use #rrggbb" % (value,)
                msg_ar = "لون غير صالح %r، استعمل #rrggbb" % (value,)
            report.error("color", p, msg, msg_ar)
    elif t == "enum":
        if value not in spec["values"]:
            report.error("enum", p, "%r is not one of %s" % (value, ", ".join(spec["values"])),
                         "%r ليست من %s" % (value, "، ".join(spec["values"])))


def _semantic(data, raw, report, base_dir):
    meta = data.get("meta") or {}
    duration = float(meta.get("duration", 8))
    if float((raw.get("meta") or {}).get("duration", duration)) < 3:
        report.error("duration", ".meta.duration", "duration must be at least 3 seconds",
                     "المدة أقل من ٣ ثوانٍ، وهذا لا ينتج فيديو معنى")

    actors = data.get("actors") or []
    if not actors:
        report.error("actors", ".actors", "the scene needs at least one actor", "المشهد بلا شخصيات")
    for i, a in enumerate(actors):
        name = a.get("model") or "humanoid_basic"
        if name not in (data.get("models") or {}) and not presets.has_model(name):
            suggestion = presets.closest(name, list(presets.bodies()) + list(presets.props()))
            report.error("model", ".actors[%d].model" % i,
                         "unknown model %r (did you mean %r?)" % (name, suggestion),
                         "مجسّم غير معروف %r (هل تقصد %r؟)" % (name, suggestion))

    for i, p in enumerate((data.get("world") or {}).get("props") or []):
        name = p.get("model") or p.get("preset")
        if name and name not in (data.get("models") or {}) and not presets.has_model(name):
            suggestion = presets.closest(name, list(presets.props()))
            report.error("prop", ".world.props[%d]" % i,
                         "unknown prop %r (did you mean %r?)" % (name, suggestion),
                         "عنصر عالم غير معروف %r (هل تقصد %r؟)" % (name, suggestion))

    sky_name = ((data.get("world") or {}).get("sky") or {}).get("preset")
    if sky_name and sky_name not in presets.skies():
        report.error("sky", ".world.sky.preset",
                     "unknown sky %r (did you mean %r?)" % (sky_name, presets.closest(sky_name, presets.skies())),
                     "سماء غير معروفة %r (هل تقصد %r؟)" % (sky_name, presets.closest(sky_name, presets.skies())))

    cam = data.get("camera") or {}
    cam_name = cam.get("preset")
    if cam_name and cam_name not in presets.cameras():
        report.error("camera", ".camera.preset",
                     "unknown camera %r (did you mean %r?)" % (cam_name, presets.closest(cam_name, presets.cameras())),
                     "كاميرا غير معروفة %r (هل تقصد %r؟)" % (cam_name, presets.closest(cam_name, presets.cameras())))

    for i, item in enumerate((data.get("animation") or {}).get("all") or []):
        name = item.get("preset")
        _beat_time(report, item, ".animation.all[%d]" % i, duration)
        if name and name not in presets.motions():
            report.error("motion", ".animation.all[%d].preset" % i,
                         "unknown motion %r (did you mean %r?)" % (name, presets.closest(name, presets.motions())),
                         "حركة غير معروفة %r (هل تقصد %r؟)" % (name, presets.closest(name, presets.motions())))

    model_names = set((data.get("models") or {}).keys())
    anim = data.get("animation") or {}
    for key, val in anim.items():
        if key == "all" or not isinstance(val, dict):
            continue
        for j, item in enumerate(val.get("presets") or []):
            name = item.get("preset")
            _beat_time(report, item, ".animation.%s.presets[%d]" % (key, j), duration)
            if name and name not in presets.motions():
                report.error("motion", ".animation.%s" % key,
                             "unknown motion %r (did you mean %r?)"
                             % (name, presets.closest(name, presets.motions())),
                             "حركة غير معروفة %r (هل تقصد %r؟)"
                             % (name, presets.closest(name, presets.motions())))
        actor_model = None
        for a in actors:
            if (a.get("name") or a.get("model") or "") == key:
                actor_model = a.get("model") or "humanoid_basic"
                break
        bones = None
        if actor_model:
            definition = (data.get("models") or {}).get(actor_model) or presets.resolve_model(actor_model) or {}
            bones = set(b.get("name") for b in definition.get("bones") or [])
        for bone in (val.get("channels") or {}):
            if bones is not None and bone not in bones:
                report.error("bone", ".animation.%s.%s" % (key, bone),
                             "model %r has no bone %r (bones: %s)"
                             % (actor_model, bone, ", ".join(sorted(bones))),
                             "المجسّم %r لا يملك عظمًا باسم %r" % (actor_model, bone))

    keys = cam.get("path") or []
    for i, k in enumerate(keys):
        t = float(k.get("t", 0))
        if t < 0 or t > duration + 1e-6:
            report.error("camera_time", ".camera.keys[%d].t" % i,
                         "camera key at %.2fs is outside the %.2fs clip" % (t, duration),
                         "مفتاح كاميرا عند %.2f ثانية خارج مدة %.2f" % (t, duration))
        if i and t < float(keys[i - 1].get("t", 0)):
            report.error("camera_order", ".camera.keys[%d].t" % i,
                         "camera keys must be in time order", "مفاتيح الكاميرا يجب أن تكون مرتبة زمنيًا")
        pos = k.get("pos") or [0, 0, 0]
        if pos[1] < -0.0:
            report.error("camera_ground", ".camera.keys[%d].pos" % i,
                         "camera below the floor (y=%r)" % pos[1], "الكاميرا تحت الأرض")
    if keys and float(keys[0].get("t", 0)) > 0.001:
        report.error("camera_start", ".camera.keys[0].t",
                     "first camera key must be at t=0", "أول مفتاح كاميرا يجب أن يكون عند الصفر")

    for i, s in enumerate(data.get("shots") or []):
        t = float(s.get("t", 0))
        if t < 0 or t > duration:
            report.error("shot_time", ".shots[%d].t" % i,
                         "preview still at %.2fs is outside the clip" % t,
                         "لقطة معاينة عند %.2f ثانية خارج المدة" % t)

    text = data.get("text")
    if text:
        from .text import unsupported
        for field in ("title", "subtitle", "banner"):
            bad = unsupported(text.get(field))
            if bad:
                report.error("text_charset", ".text.%s" % field,
                             "these characters have no glyph: %s (ASCII only)"
                             % " ".join(sorted(bad)),
                             "حروف غير مدعومة: %s (الخط يقبل الإنجليزية فقط)"
                             % " ".join(sorted(bad)))

    audio = data.get("audio")
    if audio and audio.get("file"):
        path = audio["file"]
        if not os.path.isabs(path):
            candidate = os.path.join(base_dir, path)
            if not os.path.exists(candidate) and not os.path.exists(path):
                report.error("audio", ".audio.file", "audio file not found: %s" % path,
                             "ملف الصوت غير موجود: %s" % path)

    # model build check: catches unknown bones, zero sizes and a full atlas
    models = data.get("models") or {}
    for name, definition in models.items():
        try:
            from .scene import build_model
            build_model(name, definition)
        except Exception as exc:
            report.error("model_build", ".models.%s" % name, str(exc), "خطأ في بناء المجسّم: %s" % exc)
