#!/usr/bin/env python3
"""mgba_shots.py - cold-boot a ROM, run a key route, and dump a shot + memory at every
`# shot TAG` line of the route, named by TAG instead of by frame.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 -X utf8 tools/mgba_shots.py ROM \
        --route tools/routes/match_komimap.txt --out work/gfx/p43/komi

Files: OUT/TAG_fNNNNN.png and OUT/TAG_fNNNNN_<region>.bin.
The dump frame is the END of that press line's span + --settle (default 380): a value
chooser reloads its plate over a few frames, so reading it right after the key press
returns the previous value. mgba_snap.py is the same thing for frames you already know.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgba_run import Session, plan_of  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--settle", type=int, default=380)
ap.add_argument("--regions", default="vramfull,oam,palette")
a = ap.parse_args()

SHOTS, frame = [], 0
for line in open(a.route):
    parts = line.split()
    if len(parts) < 2 or line.startswith("#"):
        continue
    frame += int(parts[0])
    if "#" in line:
        c = line.split("#", 1)[1].split()
        if c[:1] == ["shot"]:
            SHOTS.append((c[1], frame + a.settle))
print("route ends at f%d | %d shots: %s"
      % (frame, len(SHOTS), ", ".join("%s@%d" % s for s in SHOTS)))

os.makedirs(a.out, exist_ok=True)
session = Session(a.rom, plan_of(a.route))
for f in session.run([n for _, n in SHOTS], a.regions.split(",")):
    tag = next(t for t, n in SHOTS if n == f.number)
    print(tag, f.number)
    f.image.save(os.path.join(a.out, "%s_f%05d.png" % (tag, f.number)))
    for name, data in f.memory.items():
        open(os.path.join(a.out, "%s_f%05d_%s.bin" % (tag, f.number, name)), "wb").write(data)
