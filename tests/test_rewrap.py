"""rewrap.py logic tests: dp_wrap breaking invariants and the corpus fit gate.

The corpus gate is the regression net for the 22-cell / 3-line problem bubble:
a slots.tsv edit that pushes any problem-region string past it fails pytest
here - the invariant `rewrap --report` otherwise checks by hand.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from rewrap import BUDGET, MAXLINES, SLOTS, collect, dp_wrap, rewrap  # noqa: E402

ARROW = "\u2193"


def test_dp_wrap_empty_and_single_word():
    assert dp_wrap([], BUDGET, []) == [""]
    assert dp_wrap(["hello"], BUDGET, [True]) == ["hello"]


def test_dp_wrap_never_exceeds_budget_and_keeps_order():
    words = ["aaaaa", "bbbbb", "ccccc", "ddddd"]  # 23 cells with spaces > 22
    lines = dp_wrap(words, BUDGET, [False] * 4)
    assert len(lines) == 2                        # minimum lines for 23 cells
    assert all(len(ln) <= BUDGET for ln in lines)
    assert " ".join(lines) == " ".join(words)     # no word lost or reordered


def test_dp_wrap_unfixable_word_is_none():
    assert dp_wrap(["a" * (BUDGET + 1)], BUDGET, [False]) is None


def test_dp_wrap_prefers_sentence_end_breaks():
    # "Say. go now" = 11 cells in a 7-cell budget: both 2-line splits are
    # legal, but only the one after "Say." (sentence end) is cost-free.
    assert dp_wrap(["Say.", "go", "now"], 7, [True, False, False]) == [
        "Say.", "go now"]


def test_rewrap_categories():
    assert rewrap("Short line") == ("ok", None)
    # four author segments re-flow into one line that fits the bubble
    assert rewrap("aa" + ARROW + "bb" + ARROW + "cc" + ARROW + "dd") == (
        "reflow", "aa bb cc dd")
    # 4 lines of 22 cells cannot fit 3: reported for manual rephrasing
    assert rewrap(ARROW.join("x" * BUDGET for _ in range(MAXLINES + 1))) == (
        "rephrase", None)


def test_corpus_fits_problem_bubble():
    bad = [(slot, text) for slot, text in collect(SLOTS)
           if rewrap(text)[0] != "ok"]
    assert not bad, "%d slot(s) overflow the bubble, e.g. %r" % (len(bad), bad[:3])