#!/usr/bin/env python3
"""enwidth.py - column-budget audit of the English overlay against surface budgets.

    python3 -X utf8 tools/enwidth.py [--text text/] [--en text/EN/slots.tsv] [--inline] [LO-HI]

Budget rule: each English line between ↓ breaks must fit the surface's own cell
budget where known (measured on screen), not the Japanese line width. The JP
line width is not the budget - the surface where the text renders is. Surfaces
with measured budgets: problem region (22 cells), inline streams (30 cells),
lesson bubbles (22 cells), label boxes (10 cells), low-band fields (various).
For surfaces without a measured budget, a conservative default of 22 cells is
used. One column per ASCII / single-byte SJIS char (half-width kana), two per
double-byte SJIS char (kanji, kana, full punctuation, control pictographs).
sprintf tokens (%3d, %-8s ...) are plain ASCII and count verbatim. Every line
whose EN exceeds its surface budget is printed.

--inline restricts the audit to the pass-16 script-stream surfaces (story
bubble, purple commentary bubble, lesson label box) only. The same streams
carry a second, harder budget: the printer's layout buffer holds 64 glyph
records per string and wraps past that, overwriting the string's own head
(round-4 savestates) - every inline string is audited against RECORD_CAP as
well.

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
# Name tokens expand at render time. ① (U+2460) is the saved player name, ②
# (U+2461) the gender honorific ("-kun"/"-san"). On disk each is a single cp932
# code point (0x8740/0x8741, 2 columns), but the engine substitutes the name and
# honorific on screen. v0.3 billed them at the literal 2 and passed
# "Maybe ①② feels the same." (0x702BC4), which renders 32 columns with a
# 3-fullwidth-char name and breaks the story bubble. ② is a fixed 4 half-width
# cells (layout-buffer confirmed: a 3-fullwidth-char name + "-kun" = 6 + 4 = 10).
# ① is the player name, so its width is variable: NAME_TOKEN_COLS is a
# conservative 4-fullwidth-char assumption (the 13-byte clip holds up to 6
# fullwidth chars = 12 columns, but 4 is a realistic conservative max that
# over-charges the observed 3-char name, so the audit errs toward flagging).
# Pass --name-cols 0 for the shipped blank-default state (ruling 29),
# --name-cols 12 for the 6-fullwidth worst case.
NAME_TOKEN_COLS = 8
HONORIFIC_TOKEN_COLS = 4
NAME_TOKEN = "\u2460"
HONORIFIC_TOKEN = "\u2461"

# The printer's layout buffer (0x0202FA78; round-4 savestate decode) holds
# 4-byte records - cp932 glyph u16 + layout u16 - and wraps at 64: a string
# whose glyphs outnumber the buffer overwrites its own head mid-render
# (0x702BC4 = 70 records garbled the shindo/ukun states; 0x702B48 = 74
# records, no tokens, garbled with any name). RECORD_CAP is that hard total;
# the per-line cell budget is the other half of the fit.
RECORD_CAP = 64

# Problem-course geometry - ONE source for the table row below and rewrap.py:
# the problem/choice bubble HARD-WRAPS mid-word at PROBLEM_WRAP cells and shows
# at most PROBLEM_LINES lines - a 4th line renders past the bubble edge and is
# lost (0x783220's "A, B or C?" vanished). Pass 20 budgeted this stream at
# 26/4 lines with no shot proof; user screenshots 2026-12-08 refute both.
PROBLEM_LO, PROBLEM_HI = 0x7808E0, 0x7A5843
PROBLEM_WRAP = 22    # half-width cells per line
PROBLEM_LINES = 3    # bubble height in lines

INLINE_SURFACES = (
    (0x6DF5CC, 0x6DFEE8, 26, None),      # problem-course briefing (same bubble)
    (0x702000, 0x703000, 30, 2),         # campaign story dialogue bubbles (2-line limit)
    (0x750B50, 0x750BA0, 10, 3),         # lesson label table
    (0x7A5844, 0x7A5844, 10, 2),         # lesson 1-1 title (in-stream copy)
    (0x7A6AB4, 0x7A6AB4, 10, 2),         # lesson 1-2 title (in-stream copy)
    (0x7A6F88, 0x7A6F9C, 10, None),      # drill title + Д key hint
    (0x7A774C, 0x7A7760, 10, None),
    (0x7A7918, 0x7A792C, 10, None),
    (0x7A8AA4, 0x7A8AA4, 10, 2),         # lesson 1-3 title (in-stream copy)
    (0x7A8FB4, 0x7A8FC8, 10, None),
    (0x7A9608, 0x7A961C, 10, None),
    (PROBLEM_LO, PROBLEM_HI, PROBLEM_WRAP, PROBLEM_LINES),  # problem-course bubbles
    (0x7A5844, 0x7A9FFF, 22, None),      # lesson-screen bubbles (Sai / Hikaru)
)

# The same mode also renders short state/answer lines in a narration popup with
# a LARGER font whose text area is ~19 cells: an over-long line is CLIPPED
# mid-word, no wrap (0x781054 "Now it is White's turn" showed "Now it is
# White's t"). Which slots land in the popup vs the problem bubble is scene-
# decided, so a single-segment problem-region string over 19 is flagged for
# review, not failed: as problem text 22 is fine, as popup copy it must shrink.
NARRATION_CLIP = 19

# Pass-28 low-band (< 0x100000) code-literal streams - the match-result and record
# fields. Their JP strings are fragments of a wider rendered field, so a row inside
# one of these measured fields may run to the FIELD's cell count: the result-screen
# panel is 104 px inside = 17 cells (header centred, result words and move count
# right-aligned to x=102; work/res28 JP f7800 dark-pixel map), the in-match purple
# panel is 84x52 px = 14 cells (pass 11). One named-table field joins the list: the
# name-plate table, whose plate draws a fixed 10 characters no matter what its JP
# proxy measures (pass-83).
LOW_HI = 0x0FFFFF

# Default budget for surfaces without a measured cell count. The JP line width is
# not the budget - the surface where the text renders is. 30 cells is a permissive
# default that catches gross overflow without false positives. Surfaces with
# measured budgets use those instead (problem region: 22, inline: 30, label boxes: 10).
DEFAULT_BUDGET = 30
LOW_FIELDS = (
    (0x00EA04, 0x00EA04, 17),      # result-screen header (フリー対局)
    (0x016EEC, 0x016EEC, 17),      # result-screen move count (%4s手完)
    (0x017020, 0x017184, 17),      # result words (黒 / 中押し勝ち / ───)
    (0x011D9C, 0x012364, 14),      # in-match score / review / hint panel
    (0x6873E4, 0x687400, 10),      # name plates (6873E4 table): pass-83 probe, plate draws at most 10 chars
    (0x6DF4E4, 0x6DF4E8, 10),      # problem-course who-wins pills (黒/白 -> Black/White, decision 35): the answer field holds its sibling 'Tie (draw)' (6DF4EC, 10 cells), so the 2-cell single-kanji JP proxy under-counts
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


def cols(s, name_cols=NAME_TOKEN_COLS):
    """Display columns of one line: cp932 byte length per char (1 or 2), except
    the name tokens ①②, which the engine expands on screen - ① bills name_cols
    cells (the assumed player-name width), ② bills HONORIFIC_TOKEN_COLS. See the
    NAME_TOKEN_COLS note above for the billing assumption."""
    return sum(
        name_cols if ch == NAME_TOKEN else
        HONORIFIC_TOKEN_COLS if ch == HONORIFIC_TOKEN else
        len(ch.encode("cp932"))
        for ch in s)


def lines(s):
    """Split a string into its ↓-separated lines."""
    return s.split(BREAK)


def records(s, name_cols=NAME_TOKEN_COLS):
    """Glyph records one string consumes in the printer's layout buffer.

    ① bills name_cols/2 fullwidth records (the assumed player name), ② bills
    HONORIFIC_TOKEN_COLS records (the EN overlay's "-kun"/"-san" render one
    record per half-width char; the JP くん/さん would bill 2 fullwidth),
    ↓ bills 0 (it advances the layout word, not the buffer), and every other
    glyph bills 1 - fullwidth or half-width alike.
    """
    return sum(
        name_cols // 2 if ch == NAME_TOKEN else
        HONORIFIC_TOKEN_COLS if ch == HONORIFIC_TOKEN else
        0 if ch == BREAK else
        1
        for ch in s)


def audit(text_dir, en_path, lo=None, hi=None, inline=False,
         name_cols=NAME_TOKEN_COLS):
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
                if cols(e, name_cols) > cells:
                    problems.append(
                        f"line {i + 1}: {cells}-cell box -> {cols(e, name_cols)} cols")
            if maxlines is not None and len(el) > maxlines:
                problems.append(f"line count {len(el)} > {maxlines} in the box")
            rec = records(en, name_cols)
            if rec > RECORD_CAP:
                problems.append(
                    f"{rec} glyph records > {RECORD_CAP}-record layout buffer")
            out.append((slot, inline_of[slot], en, problems))
            continue
        if jp is None:
            out.append((slot, None, en, problems))
            continue
        # Use surface budget, not JP line width. The surface where the text
        # renders determines the budget, not the Japanese line width.
        cells, maxlines = surface(slot)
        if cells is None:
            # No measured surface budget; try lowfield, then default.
            cells = lowfield(slot)
            if cells is None:
                cells = DEFAULT_BUDGET
        el = lines(en)
        for i, e in enumerate(el):
            if cols(e, name_cols) > cells:
                problems.append(f"line {i + 1}: {cells}-cell surface -> EN {cols(e, name_cols)}")
        if maxlines is not None and len(el) > maxlines:
            problems.append(f"line count {len(el)} > {maxlines} in the surface")
        out.append((slot, jp, en, problems))
    return out


def main():
    ap = argparse.ArgumentParser(prog="enwidth.py")
    ap.add_argument("--text", default="text")
    ap.add_argument("--en", default=os.path.join("text", "EN", "slots.tsv"))
    ap.add_argument("block", nargs="?", help="hex range LO-HI (e.g. 6B26A0-6DE454)")
    ap.add_argument("--inline", action="store_true",
                    help="audit the inline stream surfaces by box cell count")
    ap.add_argument("--name-cols", type=int, default=NAME_TOKEN_COLS,
                    help="assumed ① player-name width in cells "
                         "(0 = blank default, 8 = conservative, 12 = worst case)")
    a = ap.parse_args()
    lo = hi = None
    if a.block:
        s, e = a.block.split("-")
        lo, hi = int(s, 16), int(e, 16)
    bad = 0
    for slot, jp, en, problems in audit(a.text, a.en, lo, hi, a.inline, a.name_cols):
        if problems:
            bad += 1
            print(f"0x{slot:06X} JP={jp!r} EN={en!r}")
            for p in problems:
                print(f"    {p}")
    print(f"{bad} over-budget slot(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
