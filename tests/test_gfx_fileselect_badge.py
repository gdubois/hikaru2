"""The red 「中断」 badge on a stored free-play game reads OPEN (pass 76).

The badge is drawn art, not engine text: the ROM holds 中断 SJIS only inside dialogue
strings, so `tools/textins.py` cannot reach it. Its carrier is the HG02+HG05 pair whose
HG02 header sits at `0xEDC5A8` (the HG05 header the file-select notes quote, `0xEDC5C0`,
is the record right after it; the tile run - and the stage's only row - is `0xEDC5D8`,
256 B = the single 32x16 item). Live proof at f7500: OAM row #2 x24 y65 tile 0x1B0 ->
OBJ VRAM 0x13600, whose bytes equal that run verbatim and reproduce the shot's kanji ink
190/190 px.

The item carries ONLY the glyph layer, so the blank face is index 0 = OBJ transparency
(322 of the 512 px, whole columns of rows 11-15): the orange plate, the white hand and the
01 slot number are other OBJs (f7500 rows #1/#11/#13) and the plate's orange is not even in
this sprite's OBJ palette 7 (black 1 / grey 2 / red 3 / white 4). The word's ink is declared
from the JP tiles, not taken modally: index 3 red (246,0,65) is the FILL (69 px) and index 1
black the OUTLINE (99 px) - modal rules would paint black letters haloed in red.

Copy: OPEN (glossary.md, 中断 records-card ruling) - the badge marks a game that was
interrupted and can be resumed, and QUIT would collide with the 中断 SELECT-bar tab
(`PA / USE` at 0x4F5A80) in the same table. Those bar/tab blocks are untouched here.

Shot proof: `work/gfx/badge/shot_{base,en}` (freeplay_quit f7200/f7500/f8100, scratch
builds with and without this stage): f7500 203 px changed, bbox x24-52 y65-75 - inside the
sprite's own box x24-55 y65-80; the red ink moves from JP 69 px x25-51 y66-74 to EN
68 px x28-50 y69-75. f7200/f8100 and the campaign A/B frames (ab_story f4720,
ab_tut f4760/f12040/f14640/f17760) are 0 px: the badge streams only on the file-select
card, so no other pass's work is disturbed.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_font           # noqa: E402
import gfxpatch           # noqa: E402
import hg05               # noqa: E402
import atlas_codec        # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)
BASE = open(ROM, "rb").read()

STAGE = "patches/gfx_fileselect_badge.tsv"
TSV = os.path.join(HERE, "..", STAGE)
PAIR = 0xEDC5A8                    # HG02 header; HG05 header 0xEDC5C0, tile run 0xEDC5D8
WORD, FACE, FILL, EDGE = "OPEN", 0, 3, 1
# the word's measured ink extent inside the 32x16 item canvas: GLYPHS 1x caps, 23x7 px, centred
BOX = (4, 4, 26, 10)


def item_px(rom: bytes):
    """(x, y) -> palette index of the badge item's 32x16 canvas."""
    labels, rel, _, do = hg05.parse(rom, PAIR)
    off, blen = do + rel[0][0], rel[0][1]
    w = hg05.item_dims(labels[0], blen // 32)[0]
    pts = {}
    for t in range(blen // 32):
        for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
            for px, v in enumerate(row):
                pts[((t % (w // 8)) * 8 + px, (t // (w // 8)) * 8 + py)] = v
    return pts


def run_window():
    _, rel, _, do = hg05.parse(BASE, PAIR)
    return do + rel[0][0], do + rel[0][0] + rel[0][1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    assert STAGE in gfx_stages(), f"{STAGE} must sit in build.py's GFX_STAGES"
    out = str(tmp_path_factory.mktemp("badge") / "patched.gba")
    gfxpatch.patch(ROM, TSV, out)
    return open(out, "rb").read()


def test_stage_is_the_badge_items_one_run():
    """One row, exactly the item's whole 256-byte tile run, and it paints: the badge has a
    single HG05 run, so no other carrier can be holding a second copy of the kanji."""
    lo, hi = run_window()
    rows = list(gfxpatch.rows(TSV))
    assert len(rows) == 1, "the badge item ships as one contiguous run"
    off, old, new = rows[0]
    assert (off, len(old)) == (lo, hi - lo), f"stage must cover {lo:#x}..{hi:#x}"
    assert len(new) == len(old) and any(a != b for a, b in zip(old, new)), "stage paints nothing"


def test_writes_stay_inside_the_badge_item(built):
    """Plate-safe: only that item's tile bytes move, so the orange plate, the white hand,
    the 01 slot number, the card and every other label stay byte-identical."""
    lo, hi = run_window()
    moved = [a for a in range(len(BASE)) if BASE[a] != built[a]]
    assert moved, "the badge stage painted nothing"
    assert all(lo <= a < hi for a in moved), "the badge stage wrote outside its item"


def test_no_kanji_residue_open_in_the_badges_own_red(built):
    """JP ink fills the item (x0-28 y0-10); after the stage everything outside the declared
    word box reads the transparent face 0, and what is left is the JP kanji's own ink pair:
    red fill 3 inside, 1 px black outline 1 - never grey 2, never the modal black fill."""
    jp, en = item_px(BASE), item_px(built)
    assert sum(v == FILL for v in jp.values()) == 69, \
        "fixture: the base ROM no longer carries the 69 px of red kanji"
    assert all(v == FACE for (x, y), v in en.items()
               if not BOX[0] <= x <= BOX[2] or not BOX[1] <= y <= BOX[3]), \
        "kanji residue outside the word box"
    ink = {v for v in en.values() if v}
    assert ink == {FILL, EDGE}, f"badge ink must be declared red {FILL} + outline {EDGE}, got {ink}"
    pitch = len(gfx_font.GLYPHS["A"][0]) + 1
    bad = [(x, y, en[(x, y)]) for i, ch in enumerate(WORD)
           for gy in range(7) for gx in range(5)
           for x, y in [(BOX[0] + i * pitch + gx, BOX[1] + gy)]
           if (en[(x, y)] == FILL) != (gfx_font.GLYPHS[ch][gy][gx] == "#")]
    assert not bad, f"'{WORD}' does not read in red 1x caps at {BOX}: {bad[:6]}"
