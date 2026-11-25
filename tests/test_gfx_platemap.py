"""tools/gfx_platemap.py: the byte->pixel map for the in-match plate strip is measured in
the emulator and the painter trusts it blindly. These checks catch the ways a measured map
goes wrong: a byte listed twice, a pixel claimed by two bytes, blocks that are not plate
art, or colour tags too similar to tell blocks apart (the failure that once put half of a
repaint 8 px to the right)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import gfx_platemap as P  # noqa: E402


def test_committed_map_is_a_clean_byte_pixel_map():
    rows = P.read_map()
    assert len(rows) > 600, "map looks truncated: %d rows" % len(rows)
    assert len(rows) == len({(b, i) for b, i, _, _ in rows}), "a byte is listed twice"
    assert len(rows) == len({(x, y) for _, _, x, y in rows}), "a pixel is claimed twice"
    for b, i, x, y in rows:
        assert b in P.BLOCKS, "%07x is not a plate block" % b
        assert 0 <= i < 64, "byte index %d outside its block" % i
        assert 176 <= x <= 239 and 0 <= y <= 15, "pixel (%d,%d) outside the strip" % (x, y)
        band = 1 if y >= 8 else 0
        assert b in P.BLOCKS[8 * band:8 * band + 8], \
            "pixel (%d,%d) in band %d mapped from block %07x" % (x, y, band, b)


def test_colour_tags_must_be_far_apart():
    cal = {0: (0, 0, 0), 0x10: (200, 0, 0), 0x20: (0, 200, 0), 0x30: (0, 0, 200),
           0x40: (200, 200, 0), 0x50: (200, 0, 200), 0x60: (0, 200, 200), 0x70: (1, 1, 1)}
    ramp = P.pick_tags(cal)
    assert 0x70 not in ramp, "a near-duplicate colour was selected"
    for a in ramp:
        for b in ramp:
            if a != b:
                assert sum((u - v) ** 2 for u, v in zip(cal[a], cal[b])) > 2700, (a, b)

    with pytest.raises(SystemExit):
        P.pick_tags({v: (7, 7, 7) for v in P.CANDIDATES})   # nothing is separable
