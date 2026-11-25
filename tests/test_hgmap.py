"""The link-dialog record table and the composite renderer, pinned against the shipped
dialog's live cells (`patches/gfx_link_cells.txt`, measured at f7970 by tools/tilecells.py):
a wrong pairing, a wrong tile-index rule or a moved origin all fail here."""
import os
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "shared", "tools"))
from atlas_codec import TILE, dec, enc  # noqa: E402

import hgmap  # noqa: E402

ROM = "rom/Hikaru no Go (Japan).gba"
CELLS = "patches/gfx_link_cells.txt"
SHIPPED = 0x3C2FC4  # the STARTING LINK PLAY dialog line, already painted

if not os.path.exists(ROM):
    pytest.skip("needs the shipped ROM", allow_module_level=True)

rom = open(ROM, "rb").read()
MAP0 = [e[1] for e in hgmap.records(rom) if e[2] == SHIPPED][0]


def test_the_table_pairs_each_record_with_a_map():
    recs = list(hgmap.records(rom))
    assert len(recs) == 13, "the table walk covers %d entries" % len(recs)
    assert [r[2] for r in recs] == sorted(r[2] for r in recs)
    for n, (off, map_off, hdr, pal) in enumerate(recs):
        assert rom[map_off:map_off + 4] == b"HG\x01\x00", "no BG map at 0x%X" % map_off
        assert struct.unpack_from("<HH", rom, map_off + 4) == (24, 8)
        blocks, bpp, _ = hgmap.hg04_ok(rom, hdr)
        assert bpp == 4 and rom[pal:pal + 4] == b"HG\x03\x00"
        assert struct.unpack_from("<I", rom, off + 12)[0] == 0, "field 4 is not zero"
        if n + 1 < len(recs):            # the records abut: the payload length is right
            assert recs[n + 1][2] == hdr + 16 + blocks * 64


def test_tile_placements_are_the_measured_cells():
    """Every tile the record's own map places lands where the live dialog shows it."""
    pay = SHIPPED + 16
    blocks, _, _ = hgmap.hg04_ok(rom, SHIPPED)
    meas = set()
    for ln in open(CELLS, encoding="utf-8"):
        f = ln.split()
        off = int(f[0], 16)
        if not pay <= off < pay + blocks * 2 * TILE or off == pay:
            continue        # tile 0 is the blank: zeroing it moves every uncovered cell
        meas.update((off, tuple(int(v) for v in c.split(","))) for c in f[2:])
    got = {(pay + t * TILE, (hgmap.ORIGIN[0] + 8 * c, hgmap.ORIGIN[1] + 8 * r))
           for c, r, t, _ in hgmap.map_entries(rom, MAP0) if t}
    assert got == meas, "placement drift at %s" % sorted(got ^ meas)[:3]


def test_a_placed_tile_round_trips_the_codec():
    raw = rom[SHIPPED + 16 + TILE:SHIPPED + 16 + 2 * TILE]   # tile 1, live at (184, 96)
    assert enc(dec(raw)) == raw
    assert any(v for row in dec(raw) for v in row)
