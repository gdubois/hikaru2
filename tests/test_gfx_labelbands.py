"""The --tile origin guard in tools/gfx_labelbands.py (tile_list).

An origin outside --box makes every crop lookup land outside the canvas, so the pass
keeps every source byte and still prints "patched N tiles" - game-1 pass 72 lost a
whole clear pass to `--tile OFF:0:0` before the painter learned to refuse it."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "shared", "tools"))
import gfx_labelbands  # noqa: E402


def test_tile_list_accepts_reachable_origins():
    assert gfx_labelbands.tile_list(["0x3C2064:88:104", "0:60:32"], (56, 8, 152, 104)) == [
        (0x3C2064, 88, 104), (0, 60, 32)]


def test_tile_list_refuses_the_dummy_origin():
    with pytest.raises(SystemExit) as e:
        gfx_labelbands.tile_list(["0x3C2304:0:0"], (56, 8, 152, 104))
    assert "paints nothing inside box" in str(e.value)


def test_tile_list_refuses_origins_past_the_far_edge_too():
    with pytest.raises(SystemExit):
        gfx_labelbands.tile_list(["1:300:200"], (56, 8, 152, 104))


def test_tile_list_edge_origin_touching_the_box_is_kept():
    # a tile whose 8x8 starts at box-x-... only fails when it cannot reach at all
    assert gfx_labelbands.tile_list(["9:55:8"], (56, 8, 152, 104)) == [(9, 55, 8)]
