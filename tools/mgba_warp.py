#!/usr/bin/env python3
"""Shoot frames after warping into an mGBA .ss0 state (screens no key route reaches).

Frames count from the state load. States freeze RAM, not the ROM, so this is a looker,
not a proof: confirm any ROM edit with a cold route run (`tools/mgba_run.py`).

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/mgba_warp.py \
        "build/Hikaru no Go (English).gba" save_states/archive_main.ss0 \
        --shot 1,60 --shot-out work/gfx/p25/state
"""
from __future__ import annotations
import argparse
import os

from mgba_run import Session, plan_of


def main() -> int:
    """Warp into STATE, shoot SHOTS, write <rom>_fNNNNNN.png under --shot-out."""
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("state")
    ap.add_argument("--shot", default="1", help="comma list of frames after the load")
    ap.add_argument("--shot-out", default="work/qa/mgba")
    ap.add_argument("--route", help="key route to drive after the warp")
    ap.add_argument("--save", help="write a state here after the run")
    args = ap.parse_args()
    shots = [int(x) for x in args.shot.split(",")]
    os.makedirs(args.shot_out, exist_ok=True)
    tag = "".join(c if c.isalnum() else "_" for c in os.path.basename(args.rom))
    plan = plan_of(args.route) if args.route else [(max(shots), "-")]
    run = Session(args.rom, plan, args.state)
    for frame in run.run(shots):
        path = os.path.join(args.shot_out, f"{tag}_f{frame.number:06d}.png")
        frame.image.save(path)
        print(f"shot f={frame.number} -> {path}")
    if args.save:
        run.save_state(args.save)
        print("state ->", args.save)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
