#!/usr/bin/env python3
"""rebalance.py - corpus-wide line rebalance for the English overlay.

Passes 122/122-cont flattened every string that fits ONE line and capped the
story bubbles, but left 2+ line strings broken wherever the Japanese broke
them. A line that ends early while the next line could absorb it is an
unnecessary break: the user's rule is the English flow, not the JP line count.

Repacks every multi-line slot at word boundaries under a per-surface cap:

- proven-budget surfaces (enwidth INLINE_SURFACES: story 30, lesson bubbles 22,
  label/title boxes 10) repack to that budget and may COLLAPSE lines
  (greedy word wrap minimises line count).
- the problem region keeps its line count (a slot there renders either in the
  22-cell bubble or in the 19-cell narration popup, scene-decided, so merging
  lines could trade one clip for another) and only re-wraps within it.
- low-band measured fields (LOW_FIELDS) keep their line count - they are
  fragments of an aligned rendered field - and repack within the field width.
- the inline band outside a measured sub-range caps at the string's PROVEN
  native width: max(JP line cols, EN line cols) - both render natively today,
  so the surface is at least that wide, and a repacked line no wider than it
  cannot overflow.  enwidth's permissive 30 is an audit threshold, not a
  proof; 22 is only the lesson-bubble measurement.
- everything else (rank-record / saved-card / mid-band stream slots outside
  the inline band) has NO proven budget: left alone, reported only.  A cap
  invented from the string's own widest line proves nothing, so repacking
  there is churn, not flow.

Wrapping is greedy max-fill at word boundaries with minimum line count - the
author's and the Japanese line ends carry NO weight (user ruling: the English
flow is what counts).  Aesthetic pass: a line never ends on a 1-column word
("I", "a") when the word fits the next line.

Dry run by default; --apply rewrites only changed slot lines.
"""
import sys
import os
import argparse

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import enwidth as E
import rewrap as RW
from slots import read_slots

BREAK = E.BREAK
SLOTS = os.path.join(TOOLS, os.pardir, "text", "EN", "slots.tsv")


def _class(slot):
    if RW.is_problem(slot):
        return "problem22"
    cells, _ = E.surface(slot)
    if cells is not None:
        return "inline%d" % cells
    if E.lowfield(slot) is not None:
        return "field%d" % E.lowfield(slot)
    return "left"


def jp_map(text_dir):
    """slot address -> JP string, from the extracted tables (audit's loader)."""
    import glob
    jp = {}
    for path in sorted(glob.glob(os.path.join(text_dir, "*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) < 5 or not c[1]:
                continue
            if c[0] not in ("ptr", "rec", "inline"):
                continue
            jp.setdefault(int(c[1], 16), c[4])
    return jp


def rebalance(slot, text, jp):
    """(category, new_text_or_None, note) for one slot string."""
    segs = E.lines(text)
    if len(segs) <= 1:
        return "single", None, None
    for seg in segs:
        if " ".join(seg.split(" ")) != seg:
            return "odd-space", None, seg
    cells, maxlines = E.surface(slot)
    in_sub = any(lo <= slot <= hi for lo, hi, _c, _m in E.INLINE_SURFACES)
    in_band = E.INLINE_LO <= slot <= E.INLINE_HI
    if RW.is_problem(slot):
        cap, keep = E.PROBLEM_WRAP, True
    elif in_sub:
        cap, keep = cells, False
    elif E.lowfield(slot) is not None:
        cap, keep = E.lowfield(slot), True
    elif in_band:
        jpsegs = E.lines(jp.get(slot, "")) if slot in jp else []
        cap = max([max(E.cols(s) for s in segs)]
                  + [max(E.cols(s) for s in j) for j in jpsegs if j])
        keep = False
    else:
        return "left", None, None
    words = [w for seg in segs for w in seg.split(" ")]
    rl = RW.dp_wrap(words, cap, [False] * len(words))
    if rl is None:
        return "unfixable", None, text
    if keep and len(rl) != len(segs):
        return "collapse-blocked", None, text
    if in_sub and maxlines is not None and len(rl) > maxlines:
        return "collapse-blocked", None, text
    # collapsing lines drops the free ↓ record but the joining space bills one:
    # a collapse can push the string past the 64-record layout buffer (65 seen).
    if E.records(BREAK.join(rl)) > E.RECORD_CAP:
        return "record-cap-blocked", None, text
    # aesthetic: never end a line on a 1-column word when it fits the next line
    for i in range(len(rl) - 1):
        while True:
            ws = rl[i].split(" ")
            if len(ws) <= 1:
                break
            last = ws[-1]
            if E.cols(last) > 1:
                break
            nxt = rl[i + 1]
            if E.cols(nxt) + 1 + E.cols(last) > cap:
                break
            rl[i] = " ".join(ws[:-1])
            rl[i + 1] = last + " " + nxt
    new = BREAK.join(rl)
    if new == text:
        return "ok", None, None
    return "rebalance", new, None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="rewrite fixed slots")
    ap.add_argument("--show", type=int, default=12, help="samples per class")
    args = ap.parse_args()

    path = os.path.normpath(SLOTS)
    jp = jp_map(os.path.join(TOOLS, os.pardir, "text"))
    cats = {}
    for slot, text in read_slots(path):
        cat, new, note = rebalance(slot, text, jp)
        cats.setdefault(cat, []).append((slot, text, new, note))
    for cat in sorted(cats):
        rows = cats[cat]
        print("%-16s %4d" % (cat, len(rows)))
    print()
    for cat in ("rebalance", "collapse-blocked", "odd-space", "unfixable"):
        rows = cats.get(cat, [])
        if not rows:
            continue
        print("=== %s (%d) ===" % (cat, len(rows)))
        for slot, text, new, note in rows[:args.show]:
            print("0x%06X [%s] old: %r" % (slot, _class(slot), text))
            if new:
                print("            new: %r" % new)
            elif note:
                print("            note: %r" % note)
        if len(rows) > args.show:
            print("  ... %d more" % (len(rows) - args.show))
        print()
    if args.apply:
        fixes = {slot: new for slot, text, new, _ in cats.get("rebalance", [])}
        changed = RW.apply_fixes(path, fixes)
        print("applied %d fixes" % changed)


if __name__ == "__main__":
    main()
