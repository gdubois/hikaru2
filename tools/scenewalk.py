#!/usr/bin/env python3
"""Scene walker: run a long key route, keep one shot per distinct screen, name the text on it.

    python3 -X utf8 tools/scenewalk.py work/gfx/pNN/scratch.gba \
        --route tools/routes/champion.txt [--poke 800:0x0202A9A8:6] [--frames 60000] \
        [--band 0,0,240,58] [--step 40] --map work/gfx/pNN/textins.log --out work/tut/walk

Every --step frames two things are compared with the last kept frame:
  * the banner BAND (default the two top rows) - a change means the scene changed;
  * the set of ROM string pointers live in RAM (the text engine's active-string slots;
    --map is the textins.log line list "0xSLOT -> 0xFBxxxx 'EN'", so every pointer is
    named back to its slot and English line).
A change in either writes that full frame as f<frame>.png and logs it. This cuts a
40 000-frame campaign walk to a Review-able pile of shots AND answers "which translated
row is on this screen?" without reading every image.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import mgba_run as R  # noqa: E402

TAIL_LO, TAIL_HI = 0x08FB0000, 0x08FC0000  # the English overlay tail (textins.py)


def poke32(core, addr: int, val: int) -> None:
    """Little-endian u32 write into EWRAM/IWRAM, as mgba_run.py --poke applies it."""
    if 0x03000000 <= addr < 0x03008000:
        mem, off = core.memory.iwram, addr - 0x03000000
    else:
        mem, off = core.memory.wram, addr - 0x02000000
    for b in range(4):
        mem.u8[off + b] = val >> (8 * b) & 0xFF


def map_of(log: str) -> dict[int, str]:
    """tail pointer -> "0xSLOT 'EN'" for every line of a textins.py mapping log."""
    out = {}
    for line in open(log, encoding="utf-8"):
        m = re.match(r"^\s*0x([0-9A-Fa-f]+) -> 0x([0-9A-Fa-f]+) (.*)", line)
        if m:
            out[int(m.group(2), 16) + 0x08000000] = f"0x{m.group(1).upper()} {m.group(3)}"
    return out


def live_pointers(memory: dict[str, bytes], tail: dict[int, str]) -> set[str]:
    """Named overlay strings whose ROM pointer is live in the sampled RAM regions."""
    hits: set[str] = set()
    for buf in memory.values():
        words = np.frombuffer(buf[: len(buf) // 4 * 4], dtype="<u4")
        for word in words[(words >= TAIL_LO) & (words < TAIL_HI)]:
            named = tail.get(int(word))
            if named:
                hits.add(named)
    return hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, default=0, help="cap; route total if 0")
    ap.add_argument("--poke", action="append", default=[], help="frame:addr:value")
    ap.add_argument("--band", default="0,0,240,58", help="x,y,w,h of the compared band")
    ap.add_argument("--step", type=int, default=30)
    ap.add_argument("--thresh", type=float, default=0.02, help="changed-pixel fraction")
    ap.add_argument("--map", help="textins.py mapping log: name the live text pointers")
    ap.add_argument("--only", help="regex: also save a shot when a live named string matches")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    x, y, w, h = (int(v) for v in a.band.split(","))
    tail = map_of(a.map) if a.map else {}
    regions = ("wram", "iwram") if tail else ()
    plan = R.plan_of(a.route)
    total = sum(span for span, _ in plan)
    if a.frames:
        total = min(total, a.frames) if total else a.frames
    poked: dict[int, list[tuple[int, int]]] = {}
    for spec in a.poke:
        frame, addr, val = (int(v, 0) for v in spec.split(":"))
        poked.setdefault(frame, []).append((addr, val & 0xFFFFFFFF))
    shots = list(range(0, total + 1, a.step)) + sorted(poked)
    os.makedirs(a.out, exist_ok=True)

    run = R.Session(a.rom, plan)
    last_band, last_text = None, set()
    kept = 0
    for fr in run.run(shots, regions):
        for addr, val in poked.get(fr.number, ()):
            poke32(run.core, addr, val)
        band = np.asarray(fr.image.crop((x, y, x + w, y + h)).convert("L"))
        text = live_pointers(fr.memory, tail) if tail else set()
        changed = last_band is None or float((band != last_band).mean()) > a.thresh
        if text != last_text or changed:
            lines = "; ".join(sorted(text)) or "-"
            print(f"f{fr.number:<6} {lines[:400]}", flush=True)
            if changed or (a.only and re.search(a.only, lines)):
                fr.image.save(os.path.join(a.out, f"f{fr.number:06d}.png"))
                kept += 1
            last_band, last_text = band, text
    print(f"ran {total} frames, kept {kept} scene shots in {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
