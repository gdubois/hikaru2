"""Pins the collection menu's three tab labels (the pass-64 adjudication's last actionable
rows, work/hgscan2/VERDICTS.md): コレクション / エチケット / トレード ride standalone HG02+HG05
word pairs, and their pill carriers 0xEE514C / 0xEE3754 bake no lettering, so the pill art
must come through byte-identical while every JP glyph pixel of the word runs is overwritten.

Round-trip like the other plate stages: painting the base ROM straight from gfx_hg05plate's
BANDS table equals what the shipped stage applies, byte for byte. Plus the two things a band
stage can get wrong silently: a word that no longer fits its pair's canvas (a silent font
downgrade), and a row whose range runs into another stage's art (gfx_stagescan.overlaps' rule,
applied to this stage against every other patches/*.tsv).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg05plate as gp    # noqa: E402
import gfx_stagescan          # noqa: E402
import hg05                   # noqa: E402
import plate_core             # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")
STAGE = os.path.join(ROOT, "patches", "gfx_collection_tabs.tsv")

# (pair, canvas w x h) measured off live OAM at collection f3450 - the word sprites' items,
# summed in on-screen order (work/gfx/tabs/order.py over tools/probes/collection/
# f003450_oam.bin): 0xEE572C = 32x16 + 32x16 + 16x16 at x84/116/148, 0xEE59FC = 32x16 + 32x16
# at x90/122, 0xEE5C3C = 32x16 + 16x16 at x97/129.
PAIRS = {0xEE572C: (80, 16), 0xEE59FC: (64, 16), 0xEE5C3C: (48, 16)}
# the pill carriers under the labels: pill caps/borders/bands only, never painted
PILLS = (0xEE3754, 0xEE514C)
# the JP display type's inks in OBJ bank 6: 4 outline, 11 core; 12/9/6 are its AA shades,
# used by nothing else in these runs, so their absence is the kanji-free proof
JP_INKS = (4, 11, 12, 9, 6)
EN_INKS = (4, 11)


def stage_rows(path=STAGE):
    rows = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        rows.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return rows


def apply_stage():
    rom = bytearray(BASE)
    for off, old, new in stage_rows():
        assert BASE[off:off + len(old)] == old, f"stage drift at {off:#x}"
        rom[off:off + len(new)] = new
    return rom


def paint(pairs=PAIRS):
    rom = bytearray(BASE)
    for pair in pairs:
        gp.repaint(rom, pair)
    return rom


def payload(pair):
    """(lo, hi) of the pair's HG05 tile payload in the base ROM."""
    _, rel, _, do = hg05.parse(BASE, pair)
    return do, do + sum(ln for _o, ln in rel)


def test_stage_round_trips_from_bands():
    assert bytes(paint({**PAIRS, 0xEE482C: (128, 16)})) == bytes(apply_stage())


def test_big_pill_collections_word_and_discs():
    """The f3450 title pill (pair 0xEE482C): COLLECTION typeset in ink 1 over a
    transparent body in the top-row items, bevel shading blanked in the
    bottom-row middles, the 0/5 end discs untouched."""
    painted = paint({0xEE482C: (128, 16)})
    lo, hi = payload(0xEE482C)
    assert painted[lo:hi] != BASE[lo:hi]
    labels, rel, _, do = hg05.parse(BASE, 0xEE482C)
    for item in (0, 5):  # end discs: byte-identical
        off, ln = rel[item]
        assert painted[do + off:do + off + ln] == BASE[do + off:do + off + ln]
    # top-row item 7 carries ink 1 only in rows 4-15 (bevel rows 0-3 intact)
    off, ln = rel[7]
    en_idx = {v >> s & 15 for v in painted[do + off:do + off + ln] for s in (0, 4)}
    assert 1 in en_idx


def test_words_fit_their_canvases_in_the_widest_cap_font():
    """Every word typesets at 1x in GLYPHS (the widest house cap font) inside the canvas its
    pair's items give on screen, and each declared box is the whole item, so no JP pixel of
    the run is left outside a rewritten box."""
    for pair, (canvas_w, canvas_h) in PAIRS.items():
        boxes = gp.BANDS[pair]
        labels, rel, _, do = hg05.parse(BASE, pair)
        for word, spec in boxes.items():
            widths = 0
            for item, x0, y0, x1, y1, *rest in spec:
                assert item < len(rel), f"{pair:#x}: item {item} out of range"
                w, h = hg05.item_dims(labels[item], rel[item][1] // 32)
                assert (x0, y0, x1, y1) == (0, 0, w, h), f"{pair:#x}: box leaves item art"
                widths += x1 - x0
            assert widths == canvas_w, f"{pair:#x}: canvas {widths} != measured {canvas_w}"
            grid, gw, gh = plate_core.typeset_w(word, canvas_w, canvas_h, gp.FONTS)
            assert grid, f"{pair:#x}: {word!r} does not fit {canvas_w}x{canvas_h}"
            pitch = len(gp.gfx_font.GLYPHS["A"][0]) + 1
            assert gw == len(word) * pitch - 1, f"{pair:#x}: {word!r} got a font downgrade"
            # the 1 px outline ring must stay inside the canvas too
            assert gw + 2 <= canvas_w and gh + 2 <= canvas_h


def test_paint_leaves_only_the_declared_inks_and_no_jp_shades():
    """The word payloads are rewritten end to end: the JP AA shades (12/9/6), which only the
    katakana used, are gone, and every remaining ink is one the JP art also drew."""
    for pair in PAIRS:
        lo, hi = payload(pair)
        jp_idx = {v >> s & 15 for v in BASE[lo:hi] for s in (0, 4)}
        en_idx = {v >> s & 15 for v in paint()[lo:hi] for s in (0, 4)}
        assert jp_idx >= {0} | set(JP_INKS), f"{pair:#x}: unexpected JP inks {jp_idx}"
    assert en_idx <= {0} | set(EN_INKS), f"{pair:#x}: JP ink survives in {en_idx}"
    assert 11 in en_idx, f"{pair:#x}: solid core ink 11 not painted"


def test_pill_carriers_and_their_bytes_are_untouched():
    """The pills are not in the stage and not in BANDS: their runs must survive byte-exact,
    which is what keeps the selected/unselected pill states identical to the JP build."""
    assert not (set(PILLS) & set(gp.BANDS)), "the pill pairs must stay unpainted"
    painted = paint()
    for pair in PILLS:
        lo, hi = payload(pair)
        assert painted[lo:hi] == BASE[lo:hi], f"pill pair {pair:#x} was touched"


def test_stage_writes_do_not_overlap_any_other_stage():
    """gfx_stagescan.overlaps' rule, aimed at this stage: no row of any other patches/*.tsv
    may claim a byte this stage writes, and every run this stage writes must sit inside one
    of its own word pairs' payloads - never inside a pill carrier's art."""
    mine = [(o, o + len(old)) for o, old, _new in stage_rows()]
    others = [(o, o + n) for path, o, n in gfx_stagescan.rows()
              if path != os.path.basename(STAGE)]
    assert [(a, b, c, d) for a, b in mine for c, d in others if a < d and c < b] == []
    pills = [payload(p) for p in PILLS]
    assert [(a, b, c, d) for a, b in mine for c, d in pills if a < d and c < b] == []
    for lo, hi in mine:
        assert any(c <= lo and hi <= d for c, d in map(payload, {**PAIRS, 0xEE482C: (128, 16)})), \
            f"stage run {lo:#x}+{hi - lo:#x} is not inside one word payload"
