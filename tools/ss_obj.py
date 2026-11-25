#!/usr/bin/env python3
"""Warp a savestate and name the ROM art of the OBJs on that screen.

The cold-boot probes (`mgba_sweep.py`, `sentinel.py`) only see screens a key route
reaches; a mid-game panel (the in-match side bar, a rank-up banner) lives behind
hours of play. This takes the user's GUI state, dumps VRAM/OAM/palette at one
frame after the load, and hands them to `objmap.py --runs` - each OBJ printed with
the contiguous ROM run it paints from.

    LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 tools/ss_obj.py \
        "build/Hikaru no Go (English).gba" save_states/freeplay_side.ss0 \
        --out work/qa/p52 --box 190:60:50:100

STATE may be an mGBA 0.11 GUI quick save (a PNG); it is unwrapped in memory.
Frames count from the state load. A state freezes RAM, not ROM: confirm any edit
with a cold route run (`docs/re/graphics.md`).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))

from mgba_run import Session  # noqa: E402
from ss_png2raw import state_of  # noqa: E402

DUMPS = ("vramfull", "oam", "palette")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("state", help="mGBA .ss0 (raw or 0.11 PNG-wrapped)")
    ap.add_argument("--frame", type=int, default=20, help="frames after the load (default 20)")
    ap.add_argument("--out", default=None, help="dir for dumps and the shot (default: a temp dir)")
    ap.add_argument("--box", help="keep OBJs intersecting x,y,w,h")
    ap.add_argument("--rom-pool", default="0:0", help="ROM range for objmap (default whole ROM)")
    args = ap.parse_args(argv)

    raw = open(args.state, "rb").read()
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        raw = state_of(raw)
    with tempfile.NamedTemporaryFile(suffix=".ss0", delete=False) as handle:
        handle.write(raw)
        state = handle.name
    out = args.out or tempfile.mkdtemp(prefix="ss_obj_")
    os.makedirs(out, exist_ok=True)
    try:
        frame = next(Session(args.rom, [(args.frame + 1, "-")], state=state).run(
            [args.frame], regions=DUMPS))
        paths = {}
        for region in DUMPS:
            path = os.path.join(out, f"{region}.bin")
            open(path, "wb").write(frame.memory[region])
            paths[region] = path
        shot = os.path.join(out, f"shot_f{frame.number:06d}.png")
        frame.image.save(shot)
        print(f"shot f={frame.number} -> {shot} "
              + " ".join(f"{r}={len(frame.memory[r])}" for r in DUMPS))
        cmd = [sys.executable, os.path.join(TOOLS, "objmap.py"),
               paths["vramfull"], paths["oam"], paths["palette"], args.rom,
               "--rom-pool", args.rom_pool, "--runs"]
        if args.box:
            cmd += ["--box", args.box]
        return subprocess.run(cmd).returncode
    finally:
        os.unlink(state)


if __name__ == "__main__":
    sys.exit(main())
