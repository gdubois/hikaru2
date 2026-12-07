#!/usr/bin/env python3
"""enwidth.py - column-budget audit of the English overlay against the JP.

    python3 -X utf8 tools/enwidth.py [--text text/] [--en text/EN/slots.tsv] [--inline] [LO-HI]

Budget rule (docs/style-guide.md "Field width"): the engine silently drops an
over-long string, so each English line between ↓ breaks must fit the display
columns of the JP line in the same position. One column per ASCII / single-byte
SJIS char (half-width kana), two per double-byte SJIS char (kanji, kana, full
punctuation, control pictographs). sprintf tokens (%3d, %-8s ...) are plain
ASCII and count verbatim. Every line whose EN exceeds its JP budget is printed.

--inline switches to the pass-16 script-stream surfaces (story bubble, purple
commentary bubble, lesson label box), where the JP column count is NOT the
budget - those boxes wrap by measured pixel width, so each line must fit the
surface's own cell count instead.

Optional LO-HI (hex, slot or string offset) restricts the audit to one block.
"""
import argparse
import glob
import os
import sys

from slots import read_slots

BREAK = "↓"  # 0x81AB line break

# Pass-18 inline script-stream surfaces, re-measured on screen in pass 103. Story
# bubbles (the scene dialogue) take 30 half-width cells a line: the text area runs
# x=24..204 = 180 px at 6 px/cell, and the box GROWS with the wrapped line count
# (three lines render fine, scratch f4950). Pass-18's 26 was a misread - the engine
# wraps the story bubble at 30, so English may use the full width. The lesson-screen
# bubbles - Sai's purple, Hikaru's yellow - take 22 and the engine breaks an over-long
# line MID-WORD, so English must break at a space there. The lesson label box (label
# table 0x750B50-0x750BA0 and the in-stream title rows) is fixed: ~67 px inside = 10
# cells a line, at most three lines. Text types out glyph by glyph: a shot taken
# mid-typing is no overflow.
INLINE_CELLS = 30
INLINE_LO, INLINE_HI = 0x700000, 0x7DFFFF
INLINE_SURFACES = (
    (0x6DF5CC, 0x6DFEE8, 26, None),      # problem-course briefing (same bubble)
    (0x750B50, 0x750BA0, 10, 3),         # lesson label table
    (0x7A5844, 0x7A5844, 10, 2),         # lesson 1-1 title (in-stream copy)
    (0x7A6AB4, 0x7A6AB4, 10, 2),         # lesson 1-2 title (in-stream copy)
    (0x7A6F88, 0x7A6F9C, 10, None),      # drill title + Д key hint
    (0x7A774C, 0x7A7760, 10, None),
    (0x7A7918, 0x7A792C, 10, None),
    (0x7A8AA4, 0x7A8AA4, 10, 2),         # lesson 1-3 title (in-stream copy)
    (0x7A8FB4, 0x7A8FC8, 10, None),
    (0x7A9608, 0x7A961C, 10, None),
    (0x7A5844, 0x7A9FFF, 22, None),      # lesson-screen bubbles (Sai / Hikaru)
)

# Pass-28 low-band (< 0x100000) code-literal streams - the match-result and record
# fields. Their JP strings are fragments of a wider rendered field, so a row inside
# one of these measured fields may run to the FIELD's cell count: the result-screen
# panel is 104 px inside = 17 cells (header centred, result words and move count
# right-aligned to x=102; work/res28 JP f7800 dark-pixel map), the in-match purple
# panel is 84x52 px = 14 cells (pass 11). Everywhere else the JP column count stays
# the budget. One named-table field joins the list: the name-plate table, whose
# plate draws a fixed 10 characters no matter what its JP proxy measures (pass-83).
LOW_HI = 0x0FFFFF
LOW_FIELDS = (
    (0x00EA04, 0x00EA04, 17),      # result-screen header (フリー対局)
    (0x016EEC, 0x016EEC, 17),      # result-screen move count (%4s手完)
    (0x017020, 0x017184, 17),      # result words (黒 / 中押し勝ち / ───)
    (0x011D9C, 0x012364, 14),      # in-match score / review / hint panel
    (0x6873E4, 0x687400, 10),      # name plates (6873E4 table): pass-83 probe, plate draws at most 10 chars
)


def surface(slot):
    """(cells a line, max lines) of the fixed box a stream slot feeds.

    (None, None) means no proven inline surface - the row keeps the JP-line proxy.
    """
    for lo, hi, cells, maxlines in INLINE_SURFACES:
        if lo <= slot <= hi:
            return cells, maxlines
    if INLINE_LO <= slot <= INLINE_HI:
        return INLINE_CELLS, None
    return None, None


def lowfield(slot):
    """Measured cell width of the fixed field a slot feeds, or None.

    Covers the low-band (< 0x100000) code-literal streams and the name-plate
    table (pass-83: a plate draws at most 10 characters).
    """
    for lo, hi, cells in LOW_FIELDS:
        if lo <= slot <= hi:
            return cells
    return None


def cols(s):
    """Display columns of one line: cp932 byte length per char (1 or 2)."""
    return sum(len(ch.encode("cp932")) for ch in s)


def lines(s):
    """Split a string into its ↓-separated lines."""
    return s.split(BREAK)


def audit(text_dir, en_path, lo=None, hi=None, inline=False):
    """[(slot, jp, en, problems)] for every overlaid slot in the block."""
    jp_of, inline_of = {}, {}
    for path in sorted(glob.glob(os.path.join(text_dir, "*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) < 5 or not c[1]:
                continue
            if c[0] not in ("ptr", "rec", "inline"):
                continue
            entry = int(c[1], 16)
            if c[0] == "inline" and not (inline or entry < LOW_HI):
                continue
            off = int(c[2], 16) if c[2] else None
            if lo is not None and not (
                lo <= entry <= hi or (off is not None and lo <= off <= hi)
            ):
                continue
            if c[0] == "inline" and entry >= LOW_HI:
                inline_of.setdefault(entry, c[4])
            else:
                jp_of.setdefault(entry, c[4])
    out, seen = [], {}
    for slot, en in read_slots(en_path):  # the value's own spaces count (grammar in tools/slots.py)
        problems = []
        if slot in seen:
            problems.append(f"duplicate slot (also: {seen[slot]!r})")
        seen[slot] = en
        jp = jp_of.get(slot)
        if jp is None and inline and slot in inline_of:
            cells, maxlines = surface(slot)
            if cells is None:
                out.append((slot, None, en, problems))
                continue
            el = lines(en)
            for i, e in enumerate(el):
                if cols(e) > cells:
                    problems.append(
                        f"line {i + 1}: {cells}-cell box -> {cols(e)} cols")
            if maxlines is not None and len(el) > maxlines:
                problems.append(f"line count {len(el)} > {maxlines} in the box")
            out.append((slot, inline_of[slot], en, problems))
            continue
        if jp is None:
            out.append((slot, None, en, problems))
            continue
        jl, el = lines(jp), lines(en)
        if len(el) > len(jl):
            problems.append(f"line count {len(jl)} -> {len(el)}")
        cells = lowfield(slot)
        for i, e in enumerate(el):
            budget = cols(jl[i]) if i < len(jl) else 0
            if cells is not None:
                budget = max(budget, cells)
            if cols(e) > budget:
                problems.append(f"line {i + 1}: {budget}-cell field -> EN {cols(e)}")
        out.append((slot, jp, en, problems))
    return out


def main():
    ap = argparse.ArgumentParser(prog="enwidth.py")
    ap.add_argument("--text", default="text")
    ap.add_argument("--en", default=os.path.join("text", "EN", "slots.tsv"))
    ap.add_argument("block", nargs="?", help="hex range LO-HI (e.g. 6B26A0-6DE454)")
    ap.add_argument("--inline", action="store_true",
                    help="audit the inline stream surfaces by box cell count")
    a = ap.parse_args()
    lo = hi = None
    if a.block:
        s, e = a.block.split("-")
        lo, hi = int(s, 16), int(e, 16)
    bad = 0
    for slot, jp, en, problems in audit(a.text, a.en, lo, hi, a.inline):
        if problems:
            bad += 1
            print(f"0x{slot:06X} JP={jp!r} EN={en!r}")
            for p in problems:
                print(f"    {p}")
    print(f"{bad} over-budget slot(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
