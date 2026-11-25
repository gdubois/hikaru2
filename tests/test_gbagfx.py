"""The generic GBA graphics decoder (tools/gbagfx.py): tile bit order and the LZ77 stream
walker. Every graphics probe and stage below them reads through these, so a flipped bit
plane or an unclamped back-reference run mislocates art silently."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import gbagfx  # noqa: E402

ROM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                   "rom", "Hikaru no Go (Japan).gba")


def test_tile_bit_order_is_the_documented_one():
    d = bytearray(32)
    d[0] = 0x80          # bitplane 0, row 0, MSB = left pixel
    d[8] = 0x40          # bitplane 1, row 0, next pixel
    px = gbagfx.tile_gba(bytes(d))
    assert px[0] == 1 and px[1] == 2, px[:4]
    assert sum(px) == 3, "ink leaked outside the two set bits"

    d = bytearray(32)
    d[0] = 0x12          # chunky: low nibble = left pixel
    px = gbagfx.tile_chunky(bytes(d))
    assert px[0] == 2 and px[1] == 1, px[:4]

    d = bytearray(range(64))
    assert gbagfx.tile_gba8(bytes(d)) == list(range(64))


def test_tile_formats_round_trip():
    px = [(x * 3 + y * 5) % 16 for y in range(8) for x in range(8)]
    for fmt in ("gba", "chunky"):
        assert gbagfx.decode(fmt, gbagfx.encode(fmt, px)) == px, fmt
    px8 = [(x * 3 + y * 5) % 256 for y in range(8) for x in range(8)]
    assert gbagfx.decode("gba8", gbagfx.encode("gba8", px8)) == px8


def test_lz77_walker_honours_the_declared_length():
    # 0b1000: three literals then a displacement-3 / length-3 copy
    base = [0b00001000, ord("A"), ord("B"), ord("C"), 0x03, 0x00]
    for n, want in ((6, b"ABCABC"), (5, b"ABCAB")):   # a run may cross the end
        s = bytes([0x10, n, 0, 0] + base)
        assert gbagfx.lz77_at(s, 0) == n
        assert gbagfx.lz77_decode(s, 0) == want, "a run must be cut at the declared length"


def test_every_lz77_block_in_the_rom_decodes_to_its_header_length():
    if not os.path.exists(ROM):
        pytest.skip("rom/ not present (gitignored input; see README)")
    rom = open(ROM, "rb").read()
    blocks = gbagfx.lz77_blocks(rom)
    assert len(blocks) > 1000, len(blocks)
    wrong = [(off, n, len(gbagfx.lz77_decode(rom, off))) for off, n in blocks]
    wrong = [b for b in wrong if b[1] != b[2]]
    assert not wrong, wrong[:5]
