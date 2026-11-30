#!/usr/bin/env python3
"""Capture a demo page to MP4 by stepping its simulation one tick at a time.

Deterministic: every simulated frame becomes exactly one video frame, however slow the machine is.
The page must expose the capture API from CONTRACT.md:
    window.demo = { ready: bool, canvas: <internal-resolution canvas>, step(n), done?: bool }
and must not run its own animation loop when the URL carries capture=1.

Usage:
    python3 tools/capture.py <page relative to project root> <query string> <max seconds> <out.mp4>
    python3 tools/capture.py demo/index.html "capture=1&autoplay=1" 60 video/demo-gameplay.mp4
Stops at <max seconds> of game time, or earlier when window.demo.done becomes true.
"""
import base64
import functools
import http.server
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS = 60
SCALE = 4  # 320x224 -> 1280x896, nearest-neighbour


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def capture(page_path: str, query: str, seconds: float, out: str) -> int:
    if not (ROOT / page_path).is_file():
        sys.exit(f"page not found: {ROOT / page_path}")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/{page_path}?{query}"
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
         "-vf", f"scale=iw*{SCALE}:ih*{SCALE}:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "14", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    errors, frames = [], 0
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(url)
            page.wait_for_function("window.demo && window.demo.ready === true", timeout=30000)
            grab = "() => { demo.step(1); return [demo.canvas.toDataURL('image/png'), demo.done === true]; }"
            while frames < round(seconds * FPS):
                data_url, done = page.evaluate(grab)
                ffmpeg.stdin.write(base64.b64decode(data_url.split(",", 1)[1]))
                frames += 1
                if done:
                    break
            browser.close()
    finally:
        ffmpeg.stdin.close()
        code = ffmpeg.wait()
        server.shutdown()
    print(f"{out}: {frames} frames = {frames / FPS:.2f} s of game time, ffmpeg exit {code}, page errors: {len(errors)}")
    for e in errors[:10]:
        print("  page error:", e)
    return 1 if (errors or code or not frames) else 0


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    sys.exit(capture(sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]))
