"""The start-of-match nigiri pill (pass 82): the black/white animation's green speech pill
(freeplay_game f3550) is raw 4bpp OBJ art with 奇数 baked in, and the cart holds exactly one
copy of it - the stage re-typesets the pill interior with "ODD". Applies the shipped
`patches/gfx_matchpill.tsv` to the base ROM in-process and decodes the eight pill tiles: the
interior rectangle must equal the GLYPHS typesetting pixel for pixel, and every pixel outside
it (ring, tail, cursor) must be byte-identical to the JP art.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_matchpill as mp   # noqa: E402
import gfxpatch              # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
STAGE = os.path.join(HERE, "..", "patches", "gfx_matchpill.tsv")


def grid(rom):
    """4bpp index grid over the pill's tile cells, keyed by screen pixel."""
    g = {}
    for off, cx, cy in mp.CELLS:
        for y in range(8):
            for x in range(8):
                b = rom[off + y * 4 + (x >> 1)]
                g[(cx + x, cy + y)] = b & 15 if not x & 1 else b >> 4
    return g


@pytest.fixture(scope="module")
def patched(tmp_path_factory):
    out = tmp_path_factory.mktemp("pill") / "patched.gba"
    gfxpatch.patch(ROM, STAGE, str(out))
    return out.read_bytes()


def test_stage_is_wired_into_the_build():
    assert "patches/gfx_matchpill.tsv" in gfx_stages()


def test_interior_is_the_retypeset_text_everything_else_is_jp(patched):
    jp, en = grid(BASE), grid(patched)
    tx = mp.INNER[0] + (mp.INNER[2] - mp.INNER[0] + 1
                       - (len(mp.TEXT) - 1) * mp.PITCH - mp.CW) // 2
    ty = mp.INNER[1] + (mp.INNER[3] - mp.INNER[1] + 1 - mp.CH) // 2
    inside = outside = 0
    for pos, want_jp in jp.items():
        x, y = pos
        if mp.INNER[0] <= x <= mp.INNER[2] and mp.INNER[1] <= y <= mp.INNER[3]:
            gx, gy = x - tx, y - ty
            ink = (0 <= gx < len(mp.TEXT) * mp.PITCH and (gx % mp.PITCH) < mp.CW
                   and 0 <= gy < mp.CH
                   and mp.GLYPHS[mp.TEXT[gx // mp.PITCH]][gy][gx % mp.PITCH] == "#")
            assert en[pos] == (mp.WHITE if ink else mp.GREEN), f"pill px {pos}: {en[pos]:#x}"
            inside += 1
        else:
            assert en[pos] == want_jp, f"pill px {pos} moved off the ring/tail"
            outside += 1
    assert inside == 24 * 11 and outside == 8 * 64 - inside
