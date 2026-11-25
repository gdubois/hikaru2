"""Stage-span guards (tools/gfx_stagescan.py): no two shipped stage rows may claim
the same ROM bytes, and a changed run may straddle the seam of two adjacent records
(the pass-49 gotcha: 0x4EB854+0x80 / 0x4EB8D4+0x200 read as one canvas)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from gfx_stagescan import merge, outside, overlaps  # noqa: E402


def test_shipped_stages_do_not_collide():
    assert overlaps() == 0


def test_adjacent_records_merge_into_one_span():
    assert merge([(0x4EB8D4, 0x4EBAD4), (0x4EB854, 0x4EB8D4)]) == [[0x4EB854, 0x4EBAD4]]
    assert merge([(20, 30), (0, 10)]) == [[0, 10], [20, 30]]
    assert merge([(0, 30), (10, 20)]) == [[0, 30]]


def seam_scratch():
    base = bytes(100)
    scratch = bytearray(base)
    scratch[8:14] = b"\xff" * 6  # straddles the seam at 10
    return base, bytes(scratch)


def test_run_straddling_a_seam_counts_as_inside():
    base, scratch = seam_scratch()
    assert outside(base, scratch, merge([(0, 10), (10, 20)])) == (1, [])
    # unmerged containment would report it: same run, two separate spans checked alone
    assert outside(base, scratch, [(0, 10), (10, 20)]) == (1, [(8, 6)])


def test_run_outside_every_span_is_reported():
    base, scratch = seam_scratch()
    painted = bytearray(scratch)  # the seam run plus one byte nobody declared
    painted[50] = 1
    runs, bad = outside(base, bytes(painted), merge([(0, 10), (10, 20)]))
    assert runs == 2 and bad == [(50, 1)]
