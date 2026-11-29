"""The free-play VS-board counter labels (pass 81): `0 勝` / `0 分` on the opponent-select
board (freeplay_support f1900) and the match-mode board (f2350) are baked glyph art in three
HG02+HG05 label pairs - the score digit beside them is engine-drawn, so only the glyph moves.
Applies the shipped `patches/gfx_vscounters.tsv` to the base ROM in-process and decodes the
three records: the JP glyph's core must be gone, the English letter must carry ink in the same
box, and every decoded pixel outside the declared label boxes must be byte-identical to the JP
art (the acceptance metric, done on the decoded canvases rather than on a screenshot).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg05plate as gp    # noqa: E402
import gfxpatch               # noqa: E402
import hg05                   # noqa: E402
from audit import gfx_stages  # noqa: E402
from atlas_codec import dec   # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
STAGE = os.path.join(HERE, "..", "patches", "gfx_vscounters.tsv")
PAIRS = (0x841148, 0x841A58, 0x842368)
CORE = 1        # white: the core ink of the JP glyphs AND of the English letters


def canvas(rom, pair, item):
    """Decoded 4bpp index grid of one HG05 item of `pair`."""
    labels, runs, _, do = hg05.parse(rom, pair)
    off, ln = runs[item]
    w, h = hg05.item_dims(labels[item], ln // 32)
    g = [[0] * w for _ in range(h)]
    for t in range(ln // 32):
        tx, ty = t % (w // 8), t // (w // 8)
        for py, row in enumerate(dec(rom[do + off + t * 32:do + off + t * 32 + 32])):
            for px, v in enumerate(row):
                g[ty * 8 + py][tx * 8 + px] = v
    return g


def label_boxes(pair):
    """item -> the set of canvas pixels the stage declares (blank + letter canvas)."""
    out = {}
    for boxes in gp.BANDS[pair].values():
        for spec in boxes:
            item, x0, y0, x1, y1 = spec[:5]
            out.setdefault(item, set()).update(
                (x, y) for y in range(y0, y1) for x in range(x0, x1))
    return out


@pytest.fixture(scope="module")
def patched(tmp_path_factory):
    out = tmp_path_factory.mktemp("vs") / "patched.gba"
    gfxpatch.patch(ROM, STAGE, str(out))
    return out.read_bytes()


def test_stage_is_wired_into_the_build():
    assert "patches/gfx_vscounters.tsv" in gfx_stages()


@pytest.mark.parametrize("pair", PAIRS)
def test_label_box_moves_and_nothing_else_does(pair, patched):
    """Ink count up in the box (a letter is set), down against the JP glyph (it was blanked),
    and zero movement outside the box."""
    box = label_boxes(pair)
    _, runs, _, _ = hg05.parse(BASE, pair)
    jp_core = en_core = moved = 0
    for i in range(len(runs)):
        jp, en = canvas(BASE, pair, i), canvas(patched, pair, i)
        for y in range(len(jp)):
            for x in range(len(jp[y])):
                if (x, y) in box.get(i, ()):
                    jp_core += jp[y][x] == CORE
                    en_core += en[y][x] == CORE
                else:
                    moved += jp[y][x] != en[y][x]
    assert not moved, f"pair {pair:#x}: {moved} decoded px moved outside the label box"
    assert jp_core > 25, f"pair {pair:#x}: the JP glyph is not inside the declared box"
    assert 10 <= en_core < jp_core, (
        f"pair {pair:#x}: box ink {en_core} (JP {jp_core}) - no letter, or the JP glyph lived")
