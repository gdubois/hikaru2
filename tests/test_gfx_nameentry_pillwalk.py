"""Ruling-23 residual (pass 68): the name-entry mode pills are OBJ sprites, and walking the
keyboard cursor onto the pill row streams one HG02+HG05 pair per pill. Each pair's own 32x16
body art carries the bright capsule AND its baked JP word (ひらがな / カタカナ / 英数字), so the
g01 blob stage - which paints the *un-highlighted* pills - left the walk state speaking
Japanese. `gfx_hg05plate`'s BANDS entries blank the word box to the capsule face; this pins
that the shipped stage is exactly that paint: no JP ink index survives in a body run, and
every pixel outside the declared box (the capsule arcs, bevel and 8x16 right cap) is
byte-identical to the base ROM.

Shot proof: work/gfx/pillwalk/NOTES.md (r_pillwalk f1850 before/after).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import atlas_codec  # noqa: E402
import gfxpatch     # noqa: E402
import hg05         # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)
BASE = open(ROM, "rb").read()

STAGE = "patches/gfx_nameentry_pillwalk.tsv"
PAIRS = (0x8231F0, 0x823370, 0x8234F0)   # ひらがな / カタカナ / 英数字, highlighted
BOX = (5, 4, 32, 12)                     # word box in body-local px (the face span of rows 4-11)
FACE, JP_INK = 6, (13, 14, 15)


def runs(pair):
    """(cap, body) = the pair's 8x16 cap and 32x16 body runs, as (offset, length)."""
    _, rel, _, do = hg05.parse(BASE, pair)
    return [(do + off, ln) for off, ln in rel[:2]]


def pixels(rom, off, ln, w=32, h=16):
    """The run's index grid (row-major 8x8 tiles)."""
    pts = [[0] * w for _ in range(h)]
    for t in range(ln // 32):
        for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
            for px, v in enumerate(row):
                pts[(t // (w // 8)) * 8 + py][(t % (w // 8)) * 8 + px] = v
    return pts


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    assert STAGE in gfx_stages(), f"{STAGE} must sit in build.py's GFX_STAGES"
    out = str(tmp_path_factory.mktemp("pillwalk") / "patched.gba")
    gfxpatch.patch(ROM, os.path.join(HERE, "..", STAGE), out)
    return open(out, "rb").read()


def test_writes_stay_inside_the_three_body_runs(built):
    windows = [runs(p)[1] for p in PAIRS]
    moved = [a for a in range(len(BASE)) if BASE[a] != built[a]]
    assert moved, "the stage painted nothing"
    assert all(any(lo <= a < lo + ln for lo, ln in windows) for a in moved), \
        "the stage wrote outside the three capsule-body runs"


def test_the_word_box_is_face_only_and_the_chrome_survives(built):
    for pair in PAIRS:
        cap, body = runs(pair)
        assert built[cap[0]:cap[0] + cap[1]] == BASE[cap[0]:cap[0] + cap[1]], \
            f"pair {pair:#x}: the 8x16 capsule cap must stay byte-identical"
        jp, en = pixels(BASE, *body), pixels(built, *body)
        assert any(jp[y][x] in JP_INK for y in range(BOX[1], BOX[3])
                   for x in range(BOX[0], BOX[2])), f"pair {pair:#x}: no JP word inside the box"
        assert all(en[y][x] == FACE for y in range(BOX[1], BOX[3])
                   for x in range(BOX[0], BOX[2])), f"pair {pair:#x}: JP ink survives the blank"
        for y in range(16):
            for x in range(32):
                assert en[y][x] not in JP_INK, f"pair {pair:#x}: ink index left at {x},{y}"
                if not (BOX[1] <= y < BOX[3] and BOX[0] <= x < BOX[2]):
                    assert en[y][x] == jp[y][x], f"pair {pair:#x}: capsule chrome moved at {x},{y}"
