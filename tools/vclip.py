#!/usr/bin/env python3
"""Record a route's frame range as an mp4 clip for LLM-vision reads.

    python3 -X utf8 tools/vclip.py ROM --route tools/routes/name_entry_type.txt \
        --range 1100,1300 [--fps 59.72] [--scale 2] [--name CLIP] \
        [--out work/qa/vclip] [--poke FRAME:ADDR:VAL]

Cold boot only - save-state warps are triage lookers, never proof. Every frame in the
range runs through mgba_run's Session and is piped raw as rgb24 into the
imageio-ffmpeg binary (work/venv, or $VISION_FFMPEG / --ffmpeg); H.264 yuv420p so any
vision backend plays it. --scale 2 gives 480x320, the size at which vision models read
glyphs comfortably. Default fps is the GBA's native 59.72 so the clip plays at real
speed; --fps 30 halves the frame feed instead (pass --keep-every 2 to drop frames).

The pure helpers (parse_range, pad_idle, find_ffmpeg, ffmpeg_cmd, clip_name) import
without the emulator so tests/test_vclip.py can exercise them on any host.
"""
from __future__ import annotations
import argparse
import glob
import os
import shutil
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
FFMPEG_GLOB = os.path.join(ROOT, "work", "venv", "lib", "python*",
                           "site-packages", "imageio_ffmpeg", "binaries", "ffmpeg-*")


def parse_range(spec):
    """'F0,F1' -> (F0, F1); raises on malformed, non-positive or reversed bounds."""
    parts = spec.split(",")
    if len(parts) != 2:
        raise ValueError("--range needs exactly two frames 'F0,F1', got %r" % spec)
    f0, f1 = (int(x) for x in parts)
    if f0 < 1 or f1 < f0:
        raise ValueError("--range bounds must be positive and ascending: %r" % spec)
    return f0, f1


def pad_idle(plan, last):
    """Append a trailing idle span so a range past the route's last keypress still runs.

    plan is [(span, keys), ...]; returns a NEW plan (the caller's list is untouched).
    """
    total = sum(span for span, _ in plan)
    if last <= total:
        return list(plan)
    return list(plan) + [(last - total, "-")]


def find_ffmpeg(explicit=None):
    """--ffmpeg, then $VISION_FFMPEG, then the venv bundle, then PATH; raises if none."""
    for cand in (explicit, os.environ.get("VISION_FFMPEG")):
        if cand:
            if not os.path.exists(cand):
                raise RuntimeError("ffmpeg not found at %s" % cand)
            return cand
    for cand in sorted(glob.glob(FFMPEG_GLOB)):
        return cand
    got = shutil.which("ffmpeg")
    if got:
        return got
    raise RuntimeError("no ffmpeg: create work/venv (python3 -m venv work/venv; "
                       "work/venv/bin/pip install imageio-ffmpeg) or set VISION_FFMPEG")


def ffmpeg_cmd(ffmpeg, width, height, fps, out):
    """The rawvideo->H.264 command; frames arrive on stdin as packed rgb24."""
    return [ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-s", "%dx%d" % (width, height),
            "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out]


def seq_cmd(ffmpeg, clip, step, outdir):
    """Decimate a clip to a frame sequence for multi-image vision reads.

    ffmpeg 9 dropped -vsync: -fps_mode passthrough is the replacement.
    """
    if step < 1:
        raise ValueError("sequence step must be >= 1, got %d" % step)
    return [ffmpeg, "-y", "-loglevel", "error", "-i", clip,
            "-vf", "select='not(mod(n\\,%d))'" % step,
            "-fps_mode", "passthrough",
            os.path.join(outdir, "f%02d.png")]


def clip_name(route, f0, f1, name=None):
    """Clip filename: --name, else the route basename plus the frame range."""
    stem = name or "%s_f%d-%d" % (os.path.splitext(os.path.basename(route))[0], f0, f1)
    return stem + ".mp4"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--range", required=True, help="F0,F1 inclusive frames from boot")
    ap.add_argument("--fps", type=float, default=59.72)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--keep-every", type=int, default=1,
                    help="encode every Nth frame (with --fps 30: real-speed half-feed)")
    ap.add_argument("--name")
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "qa", "vclip"))
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--ffmpeg", help="override the encoder binary")
    a = ap.parse_args()

    f0, f1 = parse_range(a.range)
    ffmpeg = find_ffmpeg(a.ffmpeg)
    route_path = os.path.join(ROOT, a.route) if not os.path.exists(a.route) else a.route
    if not os.path.exists(route_path):
        sys.exit("route missing: %s" % a.route)

    # lazy imports: the pure helpers above must work without the emulator bindings
    sys.path.insert(0, TOOLS)
    sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
    from PIL import Image  # noqa: E402
    from mgba_env import parse_pokes, poke, plan_of  # noqa: E402
    from mgba_run import Session  # noqa: E402

    plan = pad_idle(plan_of(route_path), f1)
    pokes = {}
    for fr, addr, val, w in parse_pokes(a.poke):
        if f0 <= fr <= f1:
            pokes.setdefault(fr, []).append((addr, val, w))
    shots = list(range(f0, f1 + 1))
    session = Session(a.rom, plan)
    want = set(shots)

    os.makedirs(a.out, exist_ok=True)
    out_path = os.path.join(a.out, clip_name(a.route, f0, f1, a.name))
    wrote = 0
    proc = None
    try:
        for fr in session.run(shots, regions=()):
            img = fr.image
            if a.scale > 1:
                img = img.resize((img.width * a.scale, img.height * a.scale),
                                 Image.NEAREST)
            if proc is None:
                proc = subprocess.Popen(
                    ffmpeg_cmd(ffmpeg, img.width, img.height, a.fps, out_path),
                    stdin=subprocess.PIPE)
            proc.stdin.write(img.tobytes())
            wrote += 1
            for addr, val, w in pokes.get(fr.number, ()):
                poke(session.core, addr, val, w)
            want.discard(fr.number)
    finally:
        if proc is not None:
            proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError("ffmpeg exited %d" % rc)
    if want:
        raise RuntimeError("route %s never reached frames %s" % (a.route, sorted(want)))
    size = os.path.getsize(out_path)
    print("clip f%d-%d -> %s (%d frames, %d bytes, fps %g)"
          % (f0, f1, out_path, wrote, size, a.fps))
    return 0


if __name__ == "__main__":
    sys.exit(main())