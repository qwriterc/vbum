"""Encoding with ffmpeg: mp4, gif, audio and preview page."""

import os
import shutil
import subprocess


class FfmpegMissing(RuntimeError):
    pass


def find_ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # optional helper, only used when present
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise FfmpegMissing(
            "ffmpeg was not found. Install it (in Colab it is already there) or set FFMPEG=/path/to/ffmpeg.")


def run(args, quiet=True):
    cmd = find_ffmpeg()
    proc = subprocess.run([cmd] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", "replace").strip().splitlines()[-12:]
        raise RuntimeError("ffmpeg failed:\n" + "\n".join(tail))
    return proc


def encode_frames(frames_dir, fps, out_path, audio=None, crf=20):
    args = ["-y", "-framerate", str(fps), "-i", os.path.join(frames_dir, "frame_%05d.png")]
    audio_file = None
    if audio:
        audio_file = audio.get("file")
        start = float(audio.get("start", 0) or 0)
        if start:
            args += ["-ss", str(start)]
        args += ["-i", audio_file]
    args += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
             "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio_file:
        level = float(audio.get("level", 0.8) or 0.8)
        args += ["-filter_complex", "[1:a]volume=%s[a]" % level, "-map", "0:v", "-map", "[a]",
                 "-c:a", "aac", "-b:a", "160k", "-shortest"]
    args.append(out_path)
    run(args)
    return out_path


def make_gif(mp4_path, gif_path, fps=12, width=360):
    palette = gif_path + ".palette.png"
    run(["-y", "-i", mp4_path, "-vf", "fps=%d,scale=%d:-1:flags=lanczos,palettegen" % (fps, width),
         palette])
    run(["-y", "-i", mp4_path, "-i", palette, "-lavfi",
         "fps=%d,scale=%d:-1:flags=lanczos[x];[x][1:v]paletteuse" % (fps, width), gif_path])
    try:
        os.remove(palette)
    except OSError:
        pass
    return gif_path


def concat(parts, out_path):
    if not parts:
        raise ValueError("nothing to concat")
    if len(parts) == 1:
        shutil.copyfile(parts[0], out_path)
        return out_path
    listing = out_path + ".txt"
    with open(listing, "w", encoding="utf-8") as fh:
        for p in parts:
            fh.write("file '%s'\n" % os.path.abspath(p).replace("'", "'\\''"))
    run(["-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out_path])
    try:
        os.remove(listing)
    except OSError:
        pass
    return out_path


PREVIEW_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { color-scheme: dark; }
  body { margin:0; background:#11141a; color:#e8eaf0; font:15px/1.5 system-ui, sans-serif;
         display:flex; flex-direction:column; align-items:center; gap:18px; padding:24px; }
  video { width:min(100%,420px); border-radius:12px; background:#000; box-shadow:0 10px 40px #0008; }
  .row { display:flex; gap:14px; flex-wrap:wrap; justify-content:center; }
  .row img { width:110px; border-radius:8px; }
  h1 { font-size:17px; font-weight:600; margin:0; letter-spacing:.02em; }
  a { color:#7fb2ff; }
</style>
</head>
<body>
<h1>__TITLE__</h1>
<video controls loop playsinline src="__VIDEO__"></video>
<div class="row">__STILLS__</div>
</body>
</html>
"""


def write_preview(path, title, video_name, stills):
    rows = "".join('<img src="%s" alt="">' % s for s in stills)
    html = PREVIEW_HTML.replace("__TITLE__", title).replace("__VIDEO__", video_name).replace("__STILLS__", rows)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path
