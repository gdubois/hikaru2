"""The game-2 record pairing rule (adjacency + flags-base), pinned on the shipped dump:
a wrong base formula or adjacency walk fails here. See docs/re/graphics.md."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import hgbank  # noqa: E402
import hgptrscan  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"

if not os.path.exists(ROM):
    pytest.skip("needs the shipped ROM", allow_module_level=True)

rom = open(ROM, "rb").read()


@pytest.mark.parametrize("map_off,atlas,blocks,bpp,flags", [
    (0xEDD3E8, 0xEDD490, 25, 8, 0x2800),   # SCORE panel, base 160
    (0xEEAC34, 0xEEB0F4, 101, 8, 0x06C0),  # attract logo, base 27
    (0xF441E4, 0xF447D0, 740, 8, 0x0200),  # name-entry/title sky bank, base 8
    (0xEDC908, 0xEDC990, 7, 4, 0x1000),    # mode-menu band, 4bpp, base 128
])
def test_map_pairs_with_the_adjacent_atlas(map_off, atlas, blocks, bpp, flags):
    w, h, end = hgbank.hg01(rom, map_off)
    found = hgbank.next_hg04(rom, end)
    assert found[:3] == (atlas, blocks, bpp)
    base = flags // (32 if bpp == 4 else 64)
    tiles = [e & 0x3FF for e in hgbank._ents(rom, map_off, w, h)]
    local = [t - base for t in tiles]
    assert min(local) >= 0, "entries below the atlas base"
    assert max(local) < blocks * (2 if bpp == 4 else 1)


def test_no_pointer_table_aims_at_hg_headers():
    # the pairing is NOT table-driven on this dump (docs/re/graphics.md)
    _, hits, tables = hgptrscan.scan(rom, 3)
    assert not tables, "unexpected consecutive pointer table: %r" % (tables[:1],)
    assert len(hits) < 400
