#!/usr/bin/env python3
"""Render a style to MP4: serve the page, drive Chromium, collect frames, mux with ffmpeg.

The browser half lives in web/lib/capture.js: it seeks every frame, posts each PNG
to this server, then posts the soundtrack as WAV. This half writes the files, finds
Chromium, and calls ffmpeg.

    python3 tools/render.py --out output/clip.mp4
    python3 tools/render.py --serve-only        # for a browser you drive yourself
"""

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME_NAMES = ("chromium", "chromium-browser", "google-chrome", "chrome",
                "google-chrome-stable", "/usr/bin/chromium")

# Chromium draws WebGL through ANGLE; these are the ways to hand it the GPU,
# tried in order until one reports a hardware renderer.
BASE_FLAGS = ["--headless=new", "--hide-scrollbars", "--no-sandbox",
              "--disable-dev-shm-usage", "--mute-audio", "--enable-gpu",
              "--ignore-gpu-blocklist", "--enable-gpu-rasterization",
              "--enable-zero-copy"]
GPU_FLAGS = [
    ["--use-gl=angle", "--use-angle=gl-egl"],
    ["--use-gl=egl"],
    ["--use-gl=angle", "--use-angle=vulkan",
     "--enable-features=Vulkan,DefaultANGLEVulkan,VulkanFromANGLE"],
]
SOFTWARE_GL = ("swiftshader", "llvmpipe", "softpipe", "software", "mesa offscreen")


def is_software(renderer):
    return any(tag in renderer.lower() for tag in SOFTWARE_GL)


def stop(proc):
    if proc is None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def find_chrome():
    env = os.environ.get("CHROME")
    if env and os.path.exists(env):
        return env
    for name in CHROME_NAMES:
        path = shutil.which(name)
        if path:
            return path
    return None


def find_ffmpeg():
    env = os.environ.get("FFMPEG")
    if env and os.path.exists(env):
        return env
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


class State:
    def __init__(self, frames_dir):
        self.frames_dir = frames_dir
        self.total = None
        self.written = 0
        self.done = threading.Event()
        self.error = None
        self.renderer = None
        self.audio_path = os.path.join(frames_dir, "audio.wav")

    def reset(self):
        self.total = None
        self.written = 0
        self.renderer = None
        self.error = None
        self.done.clear()
        os.makedirs(self.frames_dir, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    state = None

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "content-type")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _body(self):
        length = int(self.headers.get("content-length") or 0)
        return self.rfile.read(length) if length else b""

    def do_POST(self):
        state = self.state
        path = self.path.split("?")[0]
        try:
            if path == "/meta":
                meta = json.loads(self._body() or b"{}")
                state.total = int(meta.get("total") or 0)
                state.renderer = str(meta.get("renderer") or "")
                with open(os.path.join(state.frames_dir, "meta.json"), "w") as fh:
                    json.dump(meta, fh)
            elif path.startswith("/frame/"):
                index = int(path.rsplit("/", 1)[1])
                payload = json.loads(self._body() or b"{}")
                data = payload["dataUrl"].split(",", 1)[1]
                raw = base64.b64decode(data)
                with open(os.path.join(state.frames_dir, "frame_%05d.png" % index), "wb") as fh:
                    fh.write(raw)
                state.written += 1
            elif path == "/audio":
                with open(state.audio_path, "wb") as fh:
                    fh.write(self._body())
            elif path == "/done":
                state.done.set()
            else:
                raise ValueError("unknown endpoint " + path)
            self.send_response(200)
            self._cors()
            self.send_header("content-length", "0")
            self.end_headers()
        except Exception as exc:  # keep the browser alive, tell the caller
            state.error = str(exc)
            self.send_response(500)
            self._cors()
            self.end_headers()


def serve(port):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def encode(ffmpeg, frames_dir, fps, audio, out_path):
    cmd = [ffmpeg, "-y", "-loglevel", "error",
           "-framerate", str(fps), "-i", os.path.join(frames_dir, "frame_%05d.png")]
    if audio and os.path.exists(audio):
        cmd += ["-i", audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            "-movflags", "+faststart", out_path]
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + (proc.stderr or "")[-2000:])
    return cmd


def capture_with_gpu(chrome, url, config, state, args):
    """Run Chromium on GPU flags only; the first one that draws on hardware wins."""
    tried = []
    attempts = [["--disable-gpu"]] if args.software else GPU_FLAGS
    for flags in attempts:
        state.reset()
        shutil.rmtree(state.frames_dir, ignore_errors=True)
        os.makedirs(state.frames_dir, exist_ok=True)
        proc = subprocess.Popen(
            [chrome] + BASE_FLAGS + flags +
            ["--window-size=%d,%d" % (config["width"], config["height"]), url],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        probe_end = time.time() + 20
        while state.renderer is None and state.error is None and time.time() < probe_end:
            time.sleep(0.2)
        if not args.software and (state.error or not state.renderer or is_software(state.renderer)):
            tried.append(state.renderer or state.error or "no answer")
            stop(proc)
            continue
        print("gpu: " + state.renderer, flush=True)
        deadline = time.time() + args.timeout
        while not state.done.is_set() and not state.error and time.time() < deadline:
            time.sleep(0.2)
        stop(proc)
        if state.error:
            return False, "capture failed: " + state.error
        if not state.done.is_set():
            return False, "timed out after %.0fs with %d frames" % (args.timeout, state.written)
        return True, None
    return False, ("the browser never reached a GPU; renderers seen: "
                   + "; ".join(tried))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="output/clip.mp4")
    ap.add_argument("--frames", default="output/frames")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--fps", type=int, default=0, help="overrides the config")
    ap.add_argument("--serve-only", action="store_true")
    ap.add_argument("--software", action="store_true",
                    help="draw in software instead of on the GPU (machines with no GPU only)")
    ap.add_argument("--timeout", type=float, default=3600)
    args = ap.parse_args()

    frames_dir = os.path.join(ROOT, args.frames)
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    with open(os.path.join(ROOT, "web", "config.json")) as fh:
        config = json.load(fh)
    fps = args.fps or int(config.get("fps") or 30)

    state = State(frames_dir)
    Handler.state = state
    httpd = serve(args.port)
    url = "http://127.0.0.1:%d/?capture=1" % args.port
    print("serving %s on %s" % (ROOT, url), flush=True)

    chrome = None
    if not args.serve_only:
        chrome = find_chrome()
        if not chrome:
            print("no Chromium found. Install it (apt-get install -y chromium) or set CHROME=/path/to/chrome",
                  file=sys.stderr)
            httpd.shutdown()
            return 2
        ok, err = capture_with_gpu(chrome, url, config, state, args)
        httpd.shutdown()
        if not ok:
            print(err, file=sys.stderr)
            return 1
    else:
        print("serve-only: open %s in a browser to capture" % url, flush=True)
        deadline = time.time() + args.timeout
        while not state.done.is_set() and time.time() < deadline:
            if state.error:
                break
            time.sleep(0.2)
        httpd.shutdown()
        if state.error:
            print("capture failed: " + state.error, file=sys.stderr)
            return 1
        if not state.done.is_set():
            print("timed out after %.0fs with %d frames" % (args.timeout, state.written), file=sys.stderr)
            return 1

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print("no ffmpeg found; frames are in " + frames_dir, file=sys.stderr)
        return 2

    meta_path = os.path.join(frames_dir, "meta.json")
    if not args.fps and os.path.exists(meta_path):
        try:
            with open(meta_path) as fh:
                fps = int(json.load(fh).get("fps") or fps)
        except Exception:
            pass
    out_path = os.path.join(ROOT, args.out)
    encode(ffmpeg, frames_dir, fps, state.audio_path, out_path)
    size = os.path.getsize(out_path)
    print("video: %s  (%.1f MB, %d frames at %dfps)" % (args.out, size / 1e6, state.written, fps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
