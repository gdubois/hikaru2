"""Sentinel mapper (tools/sentinel.py): batch planning, nibble painting and the
colour-to-window credit, all on synthetic data - no emulator."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from sentinel import TILE, batches, color_indexes, hits, marks, paint  # noqa: E402


def bank0_palette(colors: dict[int, tuple[int, int, int]]) -> bytes:
    """1024-byte GBA palette with BG bank 0 filled from {index: 5-bit (r, g, b)}."""
    pal = bytearray(1024)
    for index, (r, g, b) in colors.items():
        v = r | g << 5 | b << 10  # GBA colour: 5-5-5 BGR, red in the low bits
        pal[2 * index], pal[2 * index + 1] = v & 0xFF, v >> 8
    return bytes(pal)


def test_color_indexes_uses_the_gba_bgr_format():
    """Real PAL RAM bytes for a 5-5-5 BGR colour of 24,24,24 (the options-screen grey)."""
    pal = bytearray(1024)
    pal[2 * 5], pal[2 * 5 + 1] = 0x18, 0x63
    assert color_indexes(bytes(pal)).get(24 << 16 | 24 << 8 | 24) == {5}


def test_batches_never_repeat_an_index():
    groups = batches(range(0, 0x200, TILE))
    assert [len(g) for g in groups] == [15, 1]
    assert all(len({i for _, i in group}) == len(group) for group in groups)
    assert groups[0][0] == (0x000, 1) and groups[0][14] == (0x1C0, 15)
    assert groups[1][0] == (0x1E0, 1)


def test_paint_sets_only_the_window_nibbles():
    rom = bytes(range(0x60))
    out = paint(rom, [(TILE, 0x0A)], TILE)
    assert out[:TILE] == rom[:TILE] and out[2 * TILE:] == rom[2 * TILE:]
    assert set(out[TILE:2 * TILE]) == {0xAA}
    assert {n for byte in out[TILE:2 * TILE] for n in (byte & 0xF, byte >> 4)} == {0x0A}


def test_marks_drop_ambiguous_and_unknown_colours():
    palette = bank0_palette({i: (i, 0, 0) for i in range(1, 16)})
    pixels = np.zeros((2, 3, 3), dtype=np.uint8)
    pixels[0, 0] = (3 << 3, 0, 0)  # BG bank 0 entry 3
    pixels[1, 2] = (12 << 3, 0, 0)  # BG bank 0 entry 12
    pixels[0, 1] = (0, 0, 0)  # the empty palette slots share black: ambiguous
    pixels[1, 0] = (7, 9, 11)  # colour no palette entry holds
    base = np.full((2, 3, 3), 9, dtype=np.uint8)
    pixels[1, 1] = (3 << 3, 0, 0)
    base[1, 1] = pixels[1, 1]  # a pixel the paint leaves alone: never credited
    marked = marks(pixels, base, color_indexes(palette))
    assert sorted(marked) == [3, 12]
    assert marked[3][0, 0] and not marked[3][1, 1] and not marked[3][1, 2]
    assert marked[12][1, 2]


def test_hits_credit_each_window_with_its_box():
    palette = bank0_palette({i: (i, 0, 0) for i in range(1, 16)})
    pixels = np.zeros((4, 4, 3), dtype=np.uint8)
    pixels[1, 0] = (3 << 3, 0, 0)
    pixels[2, 3] = (5 << 3, 0, 0)
    marked = marks(pixels, np.full((4, 4, 3), 9, dtype=np.uint8), color_indexes(palette))
    got = hits([(0x100, 3), (0x120, 5), (0x140, 9)], marked)
    assert [(hit.offset, hit.px) for hit in got] == [(0x100, 1), (0x120, 1)]
    assert got[0].box == (0, 1, 1, 2)
    assert got[1].box == (3, 2, 4, 3)


def test_obj_palette_reaches_the_mapper():
    """OBJ tiles read the second half of the palette (VRAM 0x200), so a colour there
    must be credited too - the match chrome is a mix of BG and OBJ art."""
    pal = bytearray(1024)
    index = 16 * 16 + 7  # OBJ bank 0, entry 7
    pal[2 * index], pal[2 * index + 1] = 6, 0  # 5-bit red 6
    pixels = np.zeros((1, 1, 3), dtype=np.uint8)
    pixels[0, 0] = (6 << 3, 0, 0)
    marked = marks(pixels, np.ones((1, 1, 3), dtype=np.uint8), color_indexes(bytes(pal)))
    assert 7 in marked and marked[7][0, 0]
