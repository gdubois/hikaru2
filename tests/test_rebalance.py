"""rebalance.py corpus gate: the shipped English line breaks are minimal.

User ruling (repeated over playtest rounds): a line break exists only where
the English flow needs it - never to mirror the Japanese line count, and an
early-ending line whose next line could absorb it is an unnecessary break.
rebalance.py is the tool that enforces this at repack time; this gate pins
the corpus IN its balanced state, so any slots.tsv edit that reintroduces a
mergeable break (or re-wraps past a surface cap) fails pytest here.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import enwidth as E  # noqa: E402
import rebalance as RB  # noqa: E402
import rewrap as RW  # noqa: E402
from slots import read_slots  # noqa: E402

SLOTS = os.path.normpath(RB.SLOTS)
TEXT_DIR = os.path.join(os.path.dirname(__file__), os.pardir, "text")


def test_corpus_is_balanced():
    jp = RB.jp_map(TEXT_DIR)
    dirty = []
    for slot, text in read_slots(SLOTS):
        cat, new, _note = RB.rebalance(slot, text, jp)
        if new is not None:
            dirty.append((slot, cat, text, new))
    assert not dirty, "%d slot(s) still carry an unnecessary break, e.g. %r" % (
        len(dirty), dirty[:3])


def test_story_slot_collapses_a_mergeable_break():
    # 0x702000 is the campaign story bubble: 30-cell cap, 2-line limit.
    cat, new, _note = RB.rebalance(0x702000, "aaaaaaaaaa" + E.BREAK + "bbbbbbbbbb", {})
    assert cat == "rebalance"
    assert new == "aaaaaaaaaa bbbbbbbbbb"  # 21 cells fit one 30-cell line


def test_problem_slot_keeps_its_line_count():
    # The problem region renders in either the 22-cell bubble or the 19-cell
    # popup (scene-decided), so merging there trades one clip for another:
    # line count is kept and a mergeable break is refused, not taken.
    cat, new, _note = RB.rebalance(RW.LO, "aa bb" + E.BREAK + "cc dd", {})
    assert cat == "collapse-blocked"
    assert new is None


def test_band_slots_outside_measured_surfaces_are_not_churned():
    # Inside the inline band but outside every measured sub-range the cap is
    # the string's PROVEN native width: a merge that would exceed it stays
    # broken (ok, not rebalance), and slots outside the band at all are left.
    cat, new, _note = RB.rebalance(0x7C0000, "xxxxxxx" + E.BREAK + "xxxxxxx", {})
    assert (cat, new) == ("ok", None)
    cat, new, _note = RB.rebalance(0x600000, "xxxxxxx" + E.BREAK + "xxxxxxx", {})
    assert (cat, new) == ("left", None)
