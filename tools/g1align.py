#!/usr/bin/env python3
"""Cross-check the game-2 EN overlay against game 1's translated script.

Game 1 (../hikaru/text/script.tsv, cols: slot len jp en refs) is the style
authority for strings the two games share. This lists every game-2 overlay
line whose JP string game 1 also translated but whose wording differs, so a
reviewer decides whether each difference is justified (width budget, engine
form) or a drift to fix.

    python3 -X utf8 tools/g1align.py [--g1 ../hikaru/text/script.tsv]
Exit 0 always (findings are judgement calls); the count is the signal.
Stays repo-side (pass 42 verdict): a two-game cross-check reading this repo's overlay grammar via `slots.read_slots`.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)

sys.path.insert(0, TOOLS)
from slots import read_slots  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--g1", default=os.path.join(ROOT, "..", "hikaru", "text", "script.tsv"))
    args = ap.parse_args()

    g1: dict[str, set[str]] = {}
    for row in csv.reader(open(args.g1, encoding="utf-8"), delimiter="\t"):
        if len(row) >= 4 and row[2] and row[3]:
            g1.setdefault(row[2].strip(), set()).add(row[3].strip())

    jp_by_slot: dict[int, str] = {}
    tdir = os.path.join(ROOT, "text")
    for f in os.listdir(tdir):
        if not f.endswith(".tsv"):
            continue
        for row in csv.reader(open(os.path.join(tdir, f), encoding="utf-8"), delimiter="\t"):
            if len(row) >= 5 and row[0] in ("ptr", "rec") and row[1].startswith("0x"):
                jp_by_slot.setdefault(int(row[1], 0), row[4])

    shared = diff = 0
    for slot, en in read_slots(os.path.join(tdir, "EN", "slots.tsv")):
        jp = jp_by_slot.get(slot)
        if not jp:
            continue
        opts = g1.get(jp.strip())
        if opts:
            shared += 1
            if en.strip() not in opts:
                diff += 1
                print(f"DIFF 0x{slot:06X} jp={jp!r} g2={en.strip()!r} g1={sorted(opts)}")
    print(f"shared JP strings: {shared}; wording differs: {diff}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
