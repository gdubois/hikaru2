#!/usr/bin/env python3
"""Declare every screen's screenkey window and repin it on both ROMs.

    python3 tools/screenwin.py --all
    python3 tools/screenwin.py options --route tools/routes/options.txt --frame 2550 \
        --poke 800:0x0202A9A8:6

The window is whole VRAM minus the 0x400 palette plus OAM: the screen's drawn content.
Why not the tilemap cells: the engine uploads glyph tiles at runtime into the SAME tile
indices on both ROMs (JP kana art vs EN latin art at one index), so the map is identical
JP-vs-EN and only the char data differs (measured 2026-12-17 on options f2550: 28 diff
blocks, all char/art, map blocks zero). Why not char-only: the diff also lives above
0x8000. Whole-VRAM is art-sensitive by construction and route-stable: stale char slots
from the previous screen are identical on both sides of the same route, so the digest
moves only when the drawn screen moves (CONTEXT.md: screenkey).
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_run import repin  # noqa: E402
from screenkeys import load_screenkeys  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
EN = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
# vram region index 0 = VRAM 0x400 (palette is a separate region), so 0x17C00 covers
# VRAM 0x400-0x18000; oam covers the object window.
WINDOW = "vram:0x0:0x17C00,oam:0x0:0x400"


def declare(screen: str, route: str, frame: int, pokes) -> None:
    for side, rom in (("jp", JP), ("en", EN)):
        repin(screen, side, frame, route, rom, window=WINDOW, pokes=pokes)


def collisions() -> int:
    table = load_screenkeys()
    bad = 0
    for col in ("jp", "en"):
        seen: dict[str, str] = {}
        for name, row in table.items():
            h = row["hashes"][col]
            if h in seen:
                print("COLLISION  %s %s: %s and %s" % (col, h[:8], seen[h], name))
                bad += 1
            seen[h] = name
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("screen", nargs="?")
    ap.add_argument("--route")
    ap.add_argument("--frame", type=int)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--all", action="store_true",
                    help="every qa_tour SCREENS row at its last proven frame")
    args = ap.parse_args()
    if args.all:
        from qa_tour import SCREENS
        for name, (route, shots, pokes) in SCREENS.items():
            declare(name, route, shots[-1], pokes)
    else:
        if not (args.screen and args.route and args.frame):
            ap.error("screen, --route and --frame are required without --all")
        declare(args.screen, args.route, args.frame, args.poke)
    return 1 if collisions() else 0


if __name__ == "__main__":
    sys.exit(main())