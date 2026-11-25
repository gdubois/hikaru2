#!/usr/bin/env python3
"""enwidth.py - column-budget audit of the English overlay against the JP.

    python3 -X utf8 tools/enwidth.py [--text text/] [--en text/EN/slots.tsv] [LO-HI]

Budget rule (docs/style-guide.md "Field width"): the engine silently drops an
over-long string, so each English line between ↓ breaks must fit the display
columns of the JP line in the same position. One column per ASCII / single-byte
SJIS char (half-width kana), two per double-byte SJIS char (kanji, kana, full
punctuation, control pictographs). sprintf tokens (%3d, %-8s ...) are plain
ASCII and count verbatim. Every line whose EN exceeds its JP budget is printed.

Optional LO-HI (hex, slot or string offset) restricts the audit to one block.
"""
import argparse
import glob
import os
import sys

BREAK = "↓"  # 0x81AB line break


def cols(s):
    """Display columns of one line: cp932 byte length per char (1 or 2)."""
    return sum(len(ch.encode("cp932")) for ch in s)


def lines(s):
    """Split a string into its ↓-separated lines."""
    return s.split(BREAK)


def audit(text_dir, en_path, lo=None, hi=None):
    """[(slot, jp, en, problems)] for every overlaid slot in the block."""
    jp_of = {}
    for path in sorted(glob.glob(os.path.join(text_dir, "*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) < 5 or c[0] not in ("ptr", "rec") or not c[1]:
                continue
            entry = int(c[1], 16)
            off = int(c[2], 16) if c[2] else None
            if lo is not None and not (
                lo <= entry <= hi or (off is not None and lo <= off <= hi)
            ):
                continue
            jp_of.setdefault(entry, c[4])
    out, seen = [], {}
    for line in open(en_path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        slot, en = line.split("\t", 1)
        slot = int(slot, 0)
        problems = []
        if slot in seen:
            problems.append(f"duplicate slot (also: {seen[slot]!r})")
        seen[slot] = en
        jp = jp_of.get(slot)
        if jp is None:
            out.append((slot, None, en, problems))
            continue
        jl, el = lines(jp), lines(en)
        if len(el) > len(jl):
            problems.append(f"line count {len(jl)} -> {len(el)}")
        for i, e in enumerate(el):
            budget = cols(jl[i]) if i < len(jl) else 0
            if cols(e) > budget:
                problems.append(f"line {i + 1}: JP {budget} cols -> EN {cols(e)}")
        out.append((slot, jp, en, problems))
    return out


def main():
    ap = argparse.ArgumentParser(prog="enwidth.py")
    ap.add_argument("--text", default="text")
    ap.add_argument("--en", default=os.path.join("text", "EN", "slots.tsv"))
    ap.add_argument("block", nargs="?", help="hex range LO-HI (e.g. 6B26A0-6DE454)")
    a = ap.parse_args()
    lo = hi = None
    if a.block:
        s, e = a.block.split("-")
        lo, hi = int(s, 16), int(e, 16)
    bad = 0
    for slot, jp, en, problems in audit(a.text, a.en, lo, hi):
        if problems:
            bad += 1
            print(f"0x{slot:06X} JP={jp!r} EN={en!r}")
            for p in problems:
                print(f"    {p}")
    print(f"{bad} over-budget slot(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
