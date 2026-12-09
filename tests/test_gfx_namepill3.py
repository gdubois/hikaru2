"""Ruling-23 residual: the THIRD un-highlighted name-entry mode pill still had a word.

The g01 blob stage shipped the name-entry pill row as blank / blank / "A-Z 0-9" - ruling 13
(pass 50) kept the live mode's label on purpose. Ruling 23 ripped kana entry out of the keypad, so
the Latin grid is the only mode there is and a label on the single live pill advertises a mode the
 engine can never switch to (decision 23, tools/gfx_kbddefault.py e05). Pass 100 (ruling 23, bug 1)
 blanked the third pill's JP word to the capsule face 6 and the two dead kana capsules (HIRA
 x116-151, KATA x152-187) to the panel grey 5 outright. Pass 103 goes further: the A-Z pill was
 removed from the walk too, so its whole capsule (screen x188-225 y112-125, blob tiles
 0x814280-0x814343 and 0x814640-0x814703) blanks to the panel grey 5 as well and draws nothing.
 Every byte outside the three capsules' attributed tiles - the OK bar, the A-Z keyboard grid, the
 rest of the mode-2 blob - stays byte-identical to the base ROM.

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


def test_stage_rows_write_panel_grey_never_ink():
    """Passes 100 + 103 (ruling 23, bug 1): all three mode capsules now blank to the panel grey
    5 outright (the kana capsules in pass 100, the A-Z capsule in pass 103 after the pill was
    removed too). Every row writes panel grey 5 - never the glyph ink 7, and no longer the
    capsule face 6 either - so no English word is typeset into the pill row."""
    rows = list(gfxpatch.rows(TSV))
    assert rows, "the pill stage wrote nothing"
    assert all(new == bytes([5]) for _, old, new in rows), \
        "a pill row wrote something other than panel grey 5"


def test_writes_stay_inside_the_three_capsule_tiles(built):
    """Passes 100 + 103 (ruling 23, bug 1): all three capsules now blank to panel grey, so the
    pill stage moves more bytes than the old label-blanking did - but still only inside the three
    capsules' tiles. Tile origins are floored to the 8px grid: the HIRA capsule's left cap
    (screen x116-119) sits in the tile with origin x112, and the A-Z capsule's rounded right edge
    (screen x224-225) sits in the tile with origin x224, so the strip runs origin x112..x224
    (x < 232). At pixel granularity every moved byte lands inside the capsule band x116-225 -
    nothing in the panel left of x116, nothing in the keyboard grid / right border at x226-239."""
    tiles = nb.load_map(os.path.join(HERE, "..", "tools", "nameentry_tiles.txt"))
    strip = {off for off, (x, y) in tiles.items() if 112 <= x < 232 and 112 <= y < 128}
    moved = [a for a in range(len(BASE)) if BASE[a] != built[a]]
    assert moved, "the pill stage painted nothing"
    assert all(any(off <= a < off + 64 for off in strip) for a in moved), \
        "the pill stage wrote outside the three capsules"
    off2px = {off + dy * 8 + dx: (x + dx, y + dy)
              for off, (x, y) in tiles.items() for dy in range(8) for dx in range(8)}
    outside = [a for a in moved if a in off2px and not (116 <= off2px[a][0] <= 225)]
    assert not outside, f"the pill stage wrote outside the capsule band x116-225: {outside[:4]}"


def test_third_pill_word_is_gone(built):
    """The third capsule ships a baked JP word; after pass 103 its whole face span reads
    panel grey 5 (the capsule is blanked outright), and the stage owns rows inside its tiles."""
    px = px2rom()
    p3 = [off for (x, y), off in px.items() if 188 <= x < 224 and 112 <= y < 128]
    assert any(BASE[off] == JP_INK for off in p3), \
        "fixture: the base ROM no longer carries JP ink in the third pill"
    ox = nb.PILL_X[2]
    for y in range(112, 128):
        span = nb.face_span(BASE, px, ox, y, FACE)
        if span is None:
            continue                                    # rim row, chrome only
        left = [(x, y) for x in range(span[0], span[1] + 1) if built[px[(x, y)]] != 5]
        assert not left, f"third pill row y{y} left {left[:4]}"
    rows = [o for o, _, _ in gfxpatch.rows(TSV)]
    assert any(PILL3_TILES[0] <= o < PILL3_TILES[1] or PILL3_TILES[2] <= o < PILL3_TILES[3]
               for o in rows), "no stage row touches the third pill's tiles"
