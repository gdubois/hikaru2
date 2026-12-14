import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from vramdiff import changed_runs  # noqa: E402


def test_identical_dumps_have_no_runs():
    assert changed_runs(b"\x00" * 16, b"\x00" * 16) == []


def test_single_run_covers_one_changed_byte():
    old = bytes(16)
    new = bytearray(16)
    new[5] = 1
    assert changed_runs(old, bytes(new), gap=8) == [(5, 6)]


def test_gap_below_threshold_merges_into_one_band():
    old = bytes(32)
    new = bytearray(32)
    new[4] = 7
    new[9] = 7  # 4 equal bytes between -> gap 4 < 8 -> one run
    assert changed_runs(old, bytes(new), gap=8) == [(4, 10)]


def test_gap_at_threshold_stays_split():
    old = bytes(32)
    new = bytearray(32)
    new[4] = 7
    new[13] = 7  # 8 equal bytes between -> gap 8, not < 8 -> two runs
    assert changed_runs(old, bytes(new), gap=8) == [(4, 5), (13, 14)]


def test_end_is_exclusive_and_order_preserved():
    old = bytes(16)
    new = bytearray(16)
    new[0] = 1
    new[15] = 2
    assert changed_runs(old, bytes(new), gap=0) == [(0, 1), (15, 16)]


def test_length_mismatch_raises():
    try:
        changed_runs(b"\x00", b"\x00\x00")
    except ValueError:
        return
    raise AssertionError("expected ValueError on length mismatch")