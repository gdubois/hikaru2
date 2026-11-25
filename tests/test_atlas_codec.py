"""The message-box atlas codec, the cell map and the painter, pinned against hardware.

The chunky layout (which nibble is which screen column, which byte is which row) is what
the engine actually does, not what gbagfx does: probes patch one ROM window, cold-boot the
link dialog and read the pixels back. Index 0 must draw transparent, because that is what
keeps the dialog frame clean under English letters.

Skipped without the built ROM or the mGBA shim, like tests/test_session.py."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "shared", "tools"))
from atlas_codec import TILE, dec, enc  # noqa: E402
from gfx_atlas_text import canvas, load_map, roles, tile_for  # noqa: E402

ROM = "build/Hikaru no Go (English).gba"
MAP = "patches/gfx_link_cells.txt"
RUN = 0x3C2FD4
FRAME = 7970  # the "STARTING LINK PLAY" box on tools/routes/multiplayer.txt
TILES = 154   # 0x3C2FD4..0x3C4400, the container tilecells.py swept

if not os.path.exists(ROM):  # the pure tests still need the ROM bytes
    pytest.skip("needs the built ROM", allow_module_level=True)

ROM_BYTES = open(ROM, "rb").read()


def test_codec_round_trips_every_shipped_tile():
    """dec/enc must be exact on real art, or every repaint is a byte-level rewrite."""
    for t in range(TILES):
        block = ROM_BYTES[RUN + t * TILE:RUN + (t + 1) * TILE]
        assert enc(dec(block)) == block, "tile %d at 0x%06X" % (t, RUN + t * TILE)


def test_map_covers_the_message_box_band():
    """The committed map (tools/tilecells.py) covers the six text rows and nothing that
    would repaint the whole frame."""
    wins = load_map(MAP, RUN)
    assert len(wins) >= 140, "%d windows mapped" % len(wins)
    cells = [c for _, cs in wins for c in cs]
    assert all(32 <= y <= 104 for _, y in cells)
    rows = {y for _, y in cells}
    assert len(rows) >= 6, sorted(rows)


def test_low_nibble_lights_the_even_screen_column():
    """A tile of 0x0F bytes (low nibble 15, high nibble 0) must light even columns only."""
    off, (cx, cy) = _probe_window()
    px = _shoot(_patch(ROM_BYTES, off, bytes([0x0F] * TILE)))
    cell = px[cy:cy + 8, cx:cx + 8].sum(-1)
    assert cell[:, 0::2].mean() > cell[:, 1::2].mean() + 100, (
        "low nibble did not win the even columns: %s" % cell)


def test_first_byte_lights_the_top_screen_row():
    """Row order is byte order: only the first four bytes set means only y==cy lights."""
    off, (cx, cy) = _probe_window()
    px = _shoot(_patch(ROM_BYTES, off, enc([[15] * 8 if r == 0 else [0] * 8
                                            for r in range(8)])))
    cell = px[cy:cy + 8, cx:cx + 8].sum(-1)
    assert cell[0].mean() > cell[1:].mean() + 100, (
        "byte order did not win the row order: %s" % cell)


def test_index_zero_stays_transparent_so_the_frame_shows_through():
    """Clearing a text tile to index 0 must match the shipped dialog frame there: any
    painted plate colour would leave a blotch, so the painter relies on transparency."""
    off, (cx, cy) = _probe_window()
    base, cleared = _shoot(ROM_BYTES), _shoot(_patch(ROM_BYTES, off, bytes(TILE)))
    assert np.abs(base - cleared)[cy:cy + 8, cx:cx + 8].max() <= 40, (
        "index 0 is not the dialog frame at (%d,%d): max delta %d"
        % (cx, cy, np.abs(base - cleared)[cy:cy + 8, cx:cx + 8].max()))


def _probe_window():
    """A window the map ties to exactly one cell in the bottom text row."""
    for t, cells in sorted(load_map(MAP, RUN)):
        if len(cells) == 1 and cells[0][1] == 96:
            return RUN + t * TILE, cells[0]
    raise AssertionError("no single-cell window on row 96 in %s" % MAP)


def _patch(data, off, tile):
    out = bytearray(data)
    out[off:off + TILE] = tile
    return bytes(out)


def _shoot(data):
    """Cold boot to the link dialog frame and return the screen pixels."""
    if "LD_PRELOAD" not in os.environ:
        pytest.skip("needs tools/mgba-build/mgba-shim.so (see tools/mgba_run.py)")
    from mgba_run import Session, plan_of

    os.makedirs("work/gfx", exist_ok=True)
    tmp = "work/gfx/atlas_codec_test_%d.gba" % os.getpid()
    with open(tmp, "wb") as handle:
        handle.write(data)
    try:
        frame = next(Session(tmp, plan_of("tools/routes/multiplayer.txt")).run([FRAME]))
        return np.asarray(frame.image)
    finally:
        os.remove(tmp)


def test_roles_pick_the_white_ink_and_blue_outline_indices():
    """No colour table: the ink index is the one that renders white at the cell, the
    outline index the one that renders dark blue."""
    jp = [[0] * 8 for _ in range(8)]
    jp[3][3] = 1   # white ink pixel
    jp[4][4] = 2   # blue outline pixel
    base = np.zeros((120, 240, 3), int)
    base[:] = (185, 180, 185)          # dialog frame
    base[3, 3] = (255, 255, 255)
    base[4, 4] = (74, 99, 165)
    rom = bytearray(enc(jp))
    _, ink, outline = roles(rom, 0, base, 0, 0, 0)
    assert (ink, outline) == (1, 2)


def test_tile_for_letters_only_the_glyph_pixels():
    """Letter pixels take the ink index, their shadow the outline index, everything else
    stays 0 (transparent); a tile the canvas does not touch is cleared."""
    core, shade = canvas([(0, 0, "I")])  # 'I' is a solid 5x7-ish block at the origin
    tile = tile_for(core, shade, 1, 2, 0, 0)
    assert tile[0][2] == 1, "stem pixel should take the ink index"
    assert tile[7][0] == 0, "pixels outside the glyph stay transparent"
    assert any(v == 2 for row in tile for v in row), "no shadow pixel painted"
