#!/usr/bin/env python3
"""ramgrab.py - dump RAM regions (and shots) at several frames of one cold route run.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/ramgrab.py ROM \
        --route tools/routes/freeplay.txt --grab 14000,14600 --out work/qa/g1

Writes OUT/f<N>_wram.bin, _iwram.bin and f<N>.png per grabbed frame; diff the bins with
tools/shared/tools/ramdiff.py to find the cell behind a value that changed on screen.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--grab", required=True, help="comma list of frames")
ap.add_argument("--regions", default="wram,iwram")
ap.add_argument("--out", required=True)
a = ap.parse_args()

frames = [int(x) for x in a.grab.split(",")]
regions = a.regions.split(",")
os.makedirs(a.out, exist_ok=True)
sess = R.Session(a.rom, R.plan_of(a.route))
for fr in sess.run(frames, regions):
    for name, buf in fr.memory.items():
        path = os.path.join(a.out, f"f{fr.number}_{name}.bin")
        open(path, "wb").write(buf)
    p = os.path.join(a.out, f"f{fr.number}.png")
    fr.image.save(p)
    print("grabbed f", fr.number, "->", a.out)
