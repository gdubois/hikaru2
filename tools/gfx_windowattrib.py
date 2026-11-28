#!/usr/bin/env python3
"""gfx_windowattrib.py - which screen pixels does this ROM range paint?

Fill a ROM range with a constant, replay a route to a frame, and report both diffs: the
VRAM tiles the range feeds (no PPU-register decoding needed - the counter-row art is
runtime-transcoded, so `screenprobe.py` calls those blocks `runtime` and only a ROM-side
fill pins them) and the screen rectangle the fill moves on the shot.

    python3 -X utf8 tools/gfx_windowattrib.py ROM ROUTE FRAME BASE_VRAM BASE_SHOT LO HI \
        [--step 0x100] [--val 0x00] [--poke FRAME:ADDR:VAL ...] [--dir work/gfx/wa]

    BASE_VRAM / BASE_SHOT come from the same frame on the untouched ROM:
    python3 -X utf8 tools/mgba_run.py ROM --frames F --route R --poke ... \
        --ramdump F:vramfull=v.bin --shot F --shot-out d

`--step 0x100` maps a 1 KB art canvas to its glyph rectangle; `--step 1 --val 0x33`
attributes single bytes to single screen pixels (the 0x800000-block canvas is 2 px per
byte, nibble values 0-3, 3 = white ink - pass 59's counter-label question, 2026-11-28);
`--step 0x20` attributes one planar 4bpp tile. A range that moves the whole screen is a
palette record or an LZ stream, not glyph art - check `screenprobe.py`'s `pal@` lines
before treating a big bbox as a hit.
"""
import argparse
import os
import subprocess
import sys

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("rom"); ap.add_argument("route"); ap.add_argument("frame", type=int)
ap.add_argument("base_vram"); ap.add_argument("base_shot")
ap.add_argument("lo", type=lambda v: int(v, 0)); ap.add_argument("hi", type=lambda v: int(v, 0))
ap.add_argument("--step", type=lambda v: int(v, 0), default=0x100)
ap.add_argument("--val", type=lambda v: int(v, 0), default=0x00)
ap.add_argument("--poke", action="append", default=[])
ap.add_argument("--dir", default="work/gfx/wa")
a = ap.parse_args()

ROM = open(a.rom, "rb").read()
base_v = open(a.base_vram, "rb").read()
base_px = Image.open(a.base_shot).convert("RGB").load()
D = a.dir
os.makedirs(D, exist_ok=True)
name = os.path.splitext(os.path.basename(a.rom))[0].replace(" ", "_")
shot = f"{D}/probe_gba_f{a.frame:06d}.png"

for lo in range(a.lo, a.hi, a.step):
    rb = bytearray(ROM)
    rb[lo:lo + a.step] = bytes([a.val]) * a.step
    open(f"{D}/probe.gba", "wb").write(rb)
    os.path.exists(shot) and os.remove(shot)
    vpath = f"{D}/v.bin"
    os.path.exists(vpath) and os.remove(vpath)
    cmd = [sys.executable, "-X", "utf8", "tools/mgba_run.py", f"{D}/probe.gba",
           "--frames", str(a.frame), "--route", a.route, "--shot", str(a.frame),
           "--shot-out", D, "--ramdump", f"{a.frame}:vramfull={vpath}"]
    for p in a.poke:
        cmd += ["--poke", p]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not os.path.exists(shot):
        print(f"ROM {lo:06X}+{a.step:X} RUN FAILED: {(r.stderr.strip().splitlines() or [''])[-1]}",
              flush=True)
        continue
    v = open(vpath, "rb").read()
    tiles = [o for o in range(0, 0x20000, 32) if v[o:o + 32] != base_v[o:o + 32]]
    px = Image.open(shot).convert("RGB").load()
    pts = [(x, y) for y in range(160) for x in range(240) if px[x, y] != base_px[x, y]]
    if not pts:
        continue
    box = (min(p[0] for p in pts), min(p[1] for p in pts),
           max(p[0] for p in pts), max(p[1] for p in pts))
    print(f"ROM {lo:06X}+{a.step:X} -> VRAM: " + " ".join(f"{t:05X}" for t in tiles[:12])
          + (f" (+{len(tiles) - 12})" if len(tiles) > 12 else "")
          + f" | shot {len(pts)} px bbox {box}", flush=True)
