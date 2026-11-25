#!/usr/bin/env python3
"""tilecells.py - exact ROM-window -> screen-cell map, one cold boot per window.

tools/sentinel.py credits pixels by sentinel colour, which drops every cell whose
palette can render that colour through more than one index (a message box shows the
same grey from several banks, so it comes back with holes). This probe fills ONE
window per boot with a single opaque index and lists every 8x8 cell the paint moved,
so shared tiles (one tile drawn at several cells) and ambiguous colours both map.

    python3 tools/tilecells.py ROM --route tools/routes/multiplayer.txt --shot 7970 \
        --from 0x3C2FD4 --to 0x3C4400 > work/gfx/p31/cells.txt

Output lines: "<hex off> <px> x,y x,y ..." (screen cells, 8 px each).
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TILE = 0x20
INDEX = 15  # opaque sentinel nibble; plate/outline indices are lower on this layer


def main() -> int:
    from mgba_run import Session, plan_of

    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--shot", type=int, required=True, help="frame to screenshot")
    ap.add_argument("--from", dest="frm", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--to", dest="to", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--step", type=lambda x: int(x, 0), default=TILE)
    ap.add_argument("--min", type=int, default=16, help="changed px to credit a cell")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    plan = plan_of(a.route)
    os.makedirs("work/gfx", exist_ok=True)
    tmp = f"work/gfx/tilecells_tmp_{os.getpid()}.gba"
    with open(tmp, "wb") as handle:  # base frame: same boot, nothing painted
        handle.write(rom)
    base = next(Session(tmp, plan).run([a.shot]), None)
    if base is None:
        print(f"{a.route}: never reached frame {a.shot}", file=sys.stderr)
        return 1
    basepx = np.asarray(base.image)
    try:
        for off in range(a.frm, a.to, a.step):
            patch = bytearray(rom)
            patch[off:off + a.step] = bytes([INDEX | INDEX << 4]) * a.step
            with open(tmp, "wb") as handle:
                handle.write(bytes(patch))
            frame = next(Session(tmp, plan).run([a.shot]), None)
            if frame is None:
                print(f"{a.route}: never reached frame {a.shot}", file=sys.stderr)
                return 1
            px = np.asarray(frame.image)
            ch = np.any(px != basepx, axis=2)
            cells = [(x, y) for y in range(0, px.shape[0], 8)
                     for x in range(0, px.shape[1], 8) if ch[y:y+8, x:x+8].sum() >= a.min]
            print("0x%06X %4d %s" % (off, int(ch.sum()),
                                     " ".join("%d,%d" % c for c in cells)), flush=True)
    finally:
        os.remove(tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
