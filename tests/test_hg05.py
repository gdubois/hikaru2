"""HG02+HG05 label pairs stream *verbatim* 4bpp planar OBJ tiles: the HG02 item's tile index
plus HG05's (offset, length) runs regenerate a committed VRAM dump byte-for-byte. A wrong
placement rule, header offset, or an invented bit transform fails here. See docs/re/graphics.md."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import hg05  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
TV = "work/g2recon/tv.bin"

if not (os.path.exists(ROM) and os.path.exists(TV)):
    pytest.skip("needs the shipped ROM and the f4400 VRAM dump", allow_module_level=True)

rom = open(ROM, "rb").read()
tv = open(TV, "rb").read()


@pytest.mark.parametrize("pair, lo, hi", [
    (0xEF1AC4, 0x10000, 0x103C0),   # 30 tiles: dashes/rules of the rules page
    (0xEF2744, 0x10AC0, 0x10FA0),   # 39 tiles: title-card label cells
])
def test_pair_regenerates_its_vram_window_byte_exact(pair, lo, hi):
    ts = hg05.tiles(rom, pair)
    assert ts[0][0] == lo and ts[-1][0] + 32 == hi, "window endpoints / tile packing"
    assert b"".join(t[1] for t in ts) == tv[lo:hi]


def test_titlecard_pair_packs_the_obj_tile_range_contiguously():
    # HG05@0xF54B20 (paired with HG02@0xF54AF0): 26 tiles, OBJ tiles 0x250-0x269, i.e. VRAM
    # 0x14A00-0x14D40 - the range the live f4400 replay shows, per-block identical.
    ts = hg05.tiles(rom, 0xF54AF0)
    assert len(ts) == 26 and ts[0][0] == 0x14A00 and ts[-1][0] == 0x14D20
    labels, runs, run_bytes, data = hg05.parse(rom, 0xF54AF0)
    assert [ln for _, ln in runs] == [64, 256, 256, 256]
    assert run_bytes == sum(ln for _, ln in runs) == 26 * 32
