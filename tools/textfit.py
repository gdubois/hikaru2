#!/usr/bin/env python3
"""textfit.py - EN vs JP line-budget sweep for the extracted text corpus.

Joins the per-stream JP tables (text/*.tsv) with the EN overrides
(text/EN/slots.tsv) by slot address and reports English strings that
overflow what the engine's boxes were sized for. Bubble geometry varies
per surface (measured): exercise bubbles wrap at 22hw and hold 3 lines
with no pagination (line 4 renders under the bubble); story bubbles wrap
at 30hw (pass 103) and the printer paginates them (pass 49), so extra
story lines page instead of clipping.

Streams are classified by their JP ceiling: a stream whose JP never
exceeds 3 lines is exercise-type (fixed 3-line bubble); taller streams
are story-type. Per stream:

  exercise (jp_max <= 3 lines):
    CLIP     en_lines > 3 - the box holds 3 lines; line 4+ is lost.
    MIDWORD  a ↓-segment wider than 22 cells - the printer hard-wraps
             with no space fallback (measured: "not pla|y" splits
             mid-word), so over-budget segments wrap ugly.
    CHOICE?  single-segment string wider than the 19-cell choice clip -
             choices hard-clip instead of wrapping; review by hand.
  story (jp_max >= 4 lines):
    MIDWORD  a ↓-segment wider than 30 cells.
    PAGE+    en_lines > jp_lines - informational only: the story
             printer paginates, so this costs a click, not text.

Width: a fullwidth glyph (U+2000+) is 2 halfwidth cells, else 1; the ↓
line-break marker (U+2193) splits segments and is not rendered. Strings
holding sprintf tokens (%s, %3d, ...) are skipped - their runtime width
is unknown at build time.

Usage: python3 -X utf8 tools/textfit.py [--budget 22] [--story-budget 30]
       [--choice 19] [--range LO-HI] [--text-dir DIR] [--en FILE] [--out TSV]

Exit 0 when clean, 1 when CLIP/MIDWORD/CHOICE? hits exist (PAGE+ alone
does not fail). Triage by stream before acting: a hit is only a bug on
the surface that slot actually renders on.
"""
import argparse
import glob
import math
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)


def hw(s):
    """Rendered width in halfwidth cells (↓ excluded by the caller)."""
    # cp932 byte length is the printer's width model (enwidth.cols); the old
    # ord>0x2000 rule undercounts cp932 chars below U+2000 (U+0414, the heart icon).
    return sum(len(c.encode("cp932")) for c in s)


def seg_lines(s, budget):
    """Printer lines for one ↓-joined string: each segment wraps at
    `budget` cells (an empty segment still occupies its line)."""
    return sum(max(1, math.ceil(hw(seg) / budget)) for seg in s.split("\u2193"))


def is_dynamic(s):
    return "%" in s


def load_jp(text_dir):
    """slot -> (stream file, jp text) from the per-stream tables."""
    jp = {}
    for path in sorted(glob.glob(os.path.join(text_dir, "*.tsv"))):
        name = os.path.basename(path)
        if name == "CONTROL.md" or name.startswith("EN"):
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#"):
                    continue
                cols = line.rstrip("\n").split("\t")
                if len(cols) >= 5 and cols[1].startswith("0x"):
                    jp[cols[1]] = (name, cols[4])
    return jp


def load_en(path):
    en = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or "\t" not in line:
                continue
            addr, text = line.rstrip("\n").split("\t", 1)
            if addr.startswith("0x"):
                en[addr] = text
    return en


def stream_ceilings(jp, budget):
    """stream file -> max JP printer lines at `budget`."""
    per = {}
    for slot, (stream, t) in jp.items():
        per[stream] = max(per.get(stream, 0), seg_lines(t, budget))
    return per


def classify(jptext, ent, jpl, kind, budget, story_budget, choice):
    """Violation class for one slot, or None. kind: 'ex' or 'story'."""
    enl = seg_lines(ent, budget if kind == "ex" else story_budget)
    widest = max(hw(seg) for seg in ent.split("\u2193"))
    if kind == "ex":
        if enl > 3:
            return "CLIP", enl, widest
        if widest > budget:
            return "MIDWORD", enl, widest
        if "\u2193" not in ent and widest > choice:
            return "CHOICE?", enl, widest
        return None, enl, widest
    if widest > story_budget:
        return "MIDWORD", enl, widest
    if enl > jpl:
        return "PAGE+", enl, widest
    return None, enl, widest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--budget", type=int, default=22, help="exercise printer wrap width")
    ap.add_argument("--story-budget", type=int, default=30, help="story printer wrap width")
    ap.add_argument("--choice", type=int, default=19, help="choice-bubble clip width")
    ap.add_argument("--range", help="slot-address filter LO-HI, hex (e.g. 0x750000-0x7DFFFF)")
    ap.add_argument("--text-dir", default=os.path.join(ROOT, "text"))
    ap.add_argument("--en", default=None)
    ap.add_argument("--out", help="write the report as TSV instead of stdout")
    args = ap.parse_args(argv)

    lo, hi = (None, None)
    if args.range:
        lo_s, hi_s = args.range.split("-")
        lo, hi = int(lo_s, 16), int(hi_s, 16)

    jp = load_jp(args.text_dir)
    en = load_en(args.en or os.path.join(args.text_dir, "EN", "slots.tsv"))
    ceilings = stream_ceilings(jp, args.budget)
    rows, page_plus = [], 0
    for slot, (stream, jptext) in sorted(jp.items(), key=lambda kv: int(kv[0], 16)):
        addr = int(slot, 16)
        if lo is not None and not (lo <= addr <= hi):
            continue
        ent = en.get(slot)
        if ent is None or not ent or is_dynamic(ent) or is_dynamic(jptext):
            continue
        kind = "ex" if ceilings[stream] <= 3 else "story"
        jpl = seg_lines(jptext, args.budget)
        cls, enl, widest = classify(jptext, ent, jpl, kind,
                                    args.budget, args.story_budget, args.choice)
        if cls == "PAGE+":
            page_plus += 1
            continue
        if cls:
            rows.append((cls, kind, stream, slot, jpl, enl, widest, jptext, ent))

    out = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    try:
        counts = {}
        for cls, kind, stream, slot, jpl, enl, widest, jptext, ent in rows:
            counts[cls] = counts.get(cls, 0) + 1
            print(f"{cls}\t{kind}\t{stream}\t{slot}\tjp={jpl}\ten={enl}\tw={widest}"
                  f"\t{jptext}\t{ent}", file=out)
        print(f"# {len(rows)} violations (PAGE+ informational: {page_plus}): " +
              ", ".join(f"{k}={v}" for k, v in sorted(counts.items())), file=out)
    finally:
        if args.out:
            out.close()
    return 0 if not rows else 1


if __name__ == "__main__":
    sys.exit(main())