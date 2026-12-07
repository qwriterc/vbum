"""Command line: check, preview, render."""

import argparse
import hashlib
import json
import os
import sys
import time

from . import SCHEMA_VERSION, encode, limits, load, normalize, presets, report, safety, scene as scenemod
from . import render as rendermod
from . import gpu as gpumod
from . import raster


def _prepare(path):
    """Load, normalise, validate and run the safety pass. Returns (data, report, scene, ok)."""
    rep = report.Report()
    try:
        data, text = load.read(path)
    except load.SceneError as exc:
        rep.error(exc.code, exc.path, str(exc), "تعذّر قراءة الملف: %s" % exc)
        return None, rep, None, False
    original = data
    data = normalize.normalize(data, rep)
    from . import validate
    validate.validate(data, original, rep, os.path.dirname(os.path.abspath(path)))
    if rep.errors:
        return data, rep, None, False
    try:
        sc = scenemod.Scene(data)
        sc.build()
    except Exception as exc:
        rep.error("build", ".", str(exc), "فشل بناء المشهد: %s" % exc)
        return data, rep, None, False
    for _ in range(3):
        changed = safety.run(sc, data, rep)
        if not changed:
            break
        sc = scenemod.Scene(data)
        sc.build()
    return data, rep, sc, rep.ok()


def cmd_check(args):
    data, rep, sc, ok = _prepare(args.file)
    if data:
        counts, frames = limits.check(data, rep)
        est = limits.estimate(data)
        print(rep.render("check: %s" % os.path.basename(args.file)))
        print("scene: %d actors, %d props, %d models, %d animation keys"
              % (counts["actors"], counts["props"], counts["models"], counts["keys"]))
        print("render: %s frames, %s, about %s min on one CPU"
              % (est["frames"], est["size"], est["minutes"]))
        if rep.errors:
            ok = False
    print("RESULT: %s" % ("OK" if ok else "REFUSED"))
    return 0 if ok else 1


def _frame_name(i):
    return "frame_%05d.png" % i


def _require_gpu(args):
    if getattr(args, "gpu", False) and not gpumod.available():
        print("ERROR: --gpu needs torch. Install it (pip install torch) or drop --gpu.")
        return False
    return True


def cmd_preview(args):
    if not _require_gpu(args):
        return 1
    data, rep, sc, ok = _prepare(args.file)
    if not ok:
        print(rep.render("preview: %s" % os.path.basename(args.file)))
        return 1
    out = args.out or os.path.join("output", data["meta"]["name"])
    os.makedirs(out, exist_ok=True)
    rd = rendermod.Renderer(sc, data, gpu=args.gpu)
    stills = []
    t0 = time.time()
    for s in data.get("shots") or []:
        t = float(s.get("t", 0))
        target = rd.render(t)
        name = "still_%s.png" % (s.get("label") or int(t * 10))
        path = os.path.join(out, name)
        with open(path, "wb") as fh:
            fh.write(target.png())
        stills.append(name)
        print("still %-10s %.2fs" % (name, time.time() - t0))
    rep.write(os.path.join(out, "report.txt"), "preview: %s" % data["meta"]["name"])
    encode.write_preview(os.path.join(out, "preview.html"), data["meta"]["name"], "", stills)
    print("\nopens: %s" % os.path.join(out, "preview.html"))
    return 0


def cmd_render(args):
    if not _require_gpu(args):
        return 1
    data, rep, sc, ok = _prepare(args.file)
    out = args.out or os.path.join("output", (data or {}).get("meta", {}).get("name", "scene"))
    if not ok:
        os.makedirs(out, exist_ok=True)
        rep.write(os.path.join(out, "report.txt"), "render refused")
        print(rep.render("render: %s" % os.path.basename(args.file)))
        print("RESULT: REFUSED - nothing was rendered.")
        return 1
    if args.hd:
        data["meta"]["hd"] = True
        sc = scenemod.Scene(data)
        sc.build()
    name = data["meta"]["name"]
    os.makedirs(out, exist_ok=True)
    frames_dir = os.path.join(out, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    with open(os.path.join(out, "scene.normalized.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=False)

    rd = rendermod.Renderer(sc, data, gpu=args.gpu)
    total = sc.frame_count()
    start = int(args.start or 1)
    end = int(args.end or total)
    start = max(1, min(start, total))
    end = max(start, min(end, total))
    fps = sc.fps
    print("render: %s  %dx%d  %d frames (%.1fs at %d fps)"
          % (name, rd.width, rd.height, end - start + 1, sc.duration, fps))
    if rd.gpu:
        print("backend: GPU (%s)" % (gpumod.device_name() or "torch on this CPU: no CUDA card"))
    t0 = time.time()
    for i in range(start, end + 1):
        t = (i - 1) / float(fps)
        if sc.loop and i == total + 1:
            t = 0.0
        target = rd.render(t)
        with open(os.path.join(frames_dir, _frame_name(i)), "wb") as fh:
            fh.write(target.png())
        if args.progress and (i - start) % max(1, (end - start) // 10 or 1) == 0:
            done = i - start + 1
            rate = (time.time() - t0) / done
            left = rate * (end - i)
            print("  frame %d/%d  %.2fs each  eta %.0fs" % (i, end, rate, left))
    elapsed = time.time() - t0
    print("frames done in %.1fs (%.2fs per frame)" % (elapsed, elapsed / max(1, end - start + 1)))

    audio = data.get("audio")
    if audio and not os.path.isabs(audio.get("file", "")):
        audio["file"] = os.path.join(os.path.dirname(os.path.abspath(args.file)), audio["file"])
    mp4 = os.path.join(out, name + ".mp4")
    if end - start + 1 == total:
        encode.encode_frames(frames_dir, fps, mp4, audio)
        gif = encode.make_gif(mp4, os.path.join(out, name + ".gif"))
    else:
        part_dir = os.path.join(out, "part")
        os.makedirs(part_dir, exist_ok=True)
        for f in os.listdir(frames_dir):
            idx = int(f[6:11])
            if start <= idx <= end:
                src = os.path.join(frames_dir, f)
                dst = os.path.join(part_dir, _frame_name(idx - start + 1))
                if not os.path.exists(dst):
                    os.link(src, dst) if hasattr(os, "link") else None
        mp4 = os.path.join(out, "%s_part_%05d_%05d.mp4" % (name, start, end))
        encode.encode_frames(part_dir, fps, mp4, audio)
        gif = None

    stills = [f for f in sorted(os.listdir(out)) if f.startswith("still_")]
    encode.write_preview(os.path.join(out, "preview.html"), name, os.path.basename(mp4), stills)
    rep.write(os.path.join(out, "report.txt"), "render: %s" % name)

    from . import bbmodel
    for model_name, model in sc.models.items():
        bbmodel.export(model, data, os.path.join(out, model_name + ".bbmodel"))

    print("")
    print("video:  %s" % mp4)
    if gif:
        print("gif:    %s" % gif)
    print("report: %s" % os.path.join(out, "report.txt"))
    print("open:   %s" % os.path.join(out, "preview.html"))
    print("sha256:")
    for p in (mp4, gif, os.path.join(out, "report.txt")):
        if p and os.path.exists(p):
            print("  %s  %s" % (_sha(p), os.path.basename(p)))
    if not args.keep_frames:
        for f in os.listdir(frames_dir):
            os.remove(os.path.join(frames_dir, f))
        os.rmdir(frames_dir)
    return 0


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(65536), b""):
            h.update(block)
    return h.hexdigest()[:16]


def build_parser():
    p = argparse.ArgumentParser(prog="python -m factory",
                                description="Turn a scene.json into a 3D video.")
    sub = p.add_subparsers(dest="command")

    c = sub.add_parser("check", help="validate a scene and estimate the render")
    c.add_argument("file")
    c.set_defaults(func=cmd_check)

    v = sub.add_parser("preview", help="render five stills")
    v.add_argument("file")
    v.add_argument("--out")
    v.add_argument("--gpu", action="store_true", help="draw with torch (CUDA when present)")
    v.set_defaults(func=cmd_preview)

    r = sub.add_parser("render", help="render the video")
    r.add_argument("file")
    r.add_argument("--out")
    r.add_argument("--start", type=int, default=None, help="first frame (1-based) for resume")
    r.add_argument("--end", type=int, default=None, help="last frame")
    r.add_argument("--hd", action="store_true", help="1080p output")
    r.add_argument("--gpu", action="store_true", help="draw with torch (CUDA when present)")
    r.add_argument("--keep-frames", action="store_true")
    r.add_argument("--progress", action="store_true", default=True)
    r.set_defaults(func=cmd_render)

    lib = sub.add_parser("library", help="list the preset library")
    lib.set_defaults(func=cmd_library)
    return p


def cmd_library(args):
    for group, names in presets.catalogue().items():
        print("%s (%d): %s" % (group, len(names), ", ".join(names)))
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except encode.FfmpegMissing as exc:
        print("ERROR: %s" % exc)
        return 2
    except KeyboardInterrupt:
        print("\nstopped")
        return 130
