"""Ruling-23 residual: the THIRD un-highlighted name-entry mode pill still had a word.

The g01 blob stage shipped the name-entry pill row as blank / blank / "A-Z 0-9" - ruling 13
(pass 50) kept the live mode's label on purpose. Ruling 23 ripped kana entry out of the keypad, so
the Latin grid is the only mode there is and a label on the single live pill advertises a mode the
engine can never switch to (decision 23, tools/gfx_kbddefault.py e05). The stage now blanks all
three capsule words: the third pill's JP word (blob tiles 0x814280-0x814343 and 0x814640-0x814703,
screen x188-223 y112-127) is cleared to the capsule face 6, no English glyphs are typeset, and every
byte outside the three capsules' attributed tiles - the capsule caps, the shared 2-px bevel bar, the
OK bar, the A-Z keyboard grid - stays byte-identical to the base ROM.

Shot proof: work/gfx/pill3/proof (name_entry f1015 un-highlighted before/after; r_pillwalk
f1150/f1850 walked onto the pill row). Highlighted capsules are g22's stage, unchanged here.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_nameblob as nb   # noqa: E402
import gfxpatch             # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)
BASE = open(ROM, "rb").read()

STAGE = "patches/gfx_nameentry_pills.tsv"
TSV = os.path.join(HERE, "..", STAGE)
FACE, JP_INK = 6, 7
PILL3_TILES = (0x814280, 0x814344, 0x814640, 0x814704)   # the two tile runs under pill x188-223


def px2rom():
    tiles = nb.load_map(os.path.join(HERE, "..", "tools", "nameentry_tiles.txt"))
    return {(x + dx, y + dy): off + dy * 8 + dx
            for off, (x, y) in tiles.items() for dx in range(8) for dy in range(8)}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    assert STAGE in gfx_stages(), f"{STAGE} must sit in build.py's GFX_STAGES"
    out = str(tmp_path_factory.mktemp("pill3") / "patched.gba")
    gfxpatch.patch(ROM, TSV, out)
    return open(out, "rb").read()


def test_stage_rows_are_anchor_size_and_face_only():
    """Anchor + size of the pill stage, and the blanking contract: every row writes the capsule
    face and nothing else - no English glyph is typeset, so no ink-index byte appears."""
    rows = list(gfxpatch.rows(TSV))
    BASE_VALS = {1, 4, 5, 7}   # JP ink, glyph AA, cap shading at a face-span edge
    assert all(new == bytes([FACE]) and old[0] in BASE_VALS
               for _, old, new in rows), "a pill row wrote something but the capsule face"


def test_writes_stay_inside_the_three_capsule_tiles(built):
    """Caps/bevel byte-identical: only pixels on the pill-strip tiles may move, so the
    capsule ends, the shared bevel bar, the OK bar and the keyboard grid are untouched."""
    strip = {off for off, (x, y) in nb.load_map(
        os.path.join(HERE, "..", "tools", "nameentry_tiles.txt")).items()
        if 116 <= x < 224 and 112 <= y < 128}
    moved = [a for a in range(len(BASE)) if BASE[a] != built[a]]
    assert moved, "the pill stage painted nothing"
    assert all(any(off <= a < off + 64 for off in strip) for a in moved), \
        "the pill stage wrote outside the three capsules"


def test_third_pill_word_is_gone(built):
    """The third capsule ships a baked JP word; after the stage its whole face span reads
    face 6 on every row, and the stage owns rows inside that capsule's tiles."""
    px = px2rom()
    p3 = [off for (x, y), off in px.items() if 188 <= x < 224 and 112 <= y < 128]
    assert any(BASE[off] == JP_INK for off in p3), \
        "fixture: the base ROM no longer carries JP ink in the third pill"
    ox = nb.PILL_X[2]
    for y in range(112, 128):
        span = nb.face_span(BASE, px, ox, y, FACE)
        if span is None:
            continue                                    # rim row, chrome only
        left = [(x, y) for x in range(span[0], span[1] + 1) if built[px[(x, y)]] != FACE]
        assert not left, f"third pill row y{y} left {left[:4]}"
    rows = [o for o, _, _ in gfxpatch.rows(TSV)]
    assert any(PILL3_TILES[0] <= o < PILL3_TILES[1] or PILL3_TILES[2] <= o < PILL3_TILES[3]
               for o in rows), "no stage row touches the third pill's tiles"
