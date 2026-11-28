"""tools/compliance.py - the name-order/Avoid gate: green on the shipped
overlay, and provably able to catch a violation (the regexes must not rot)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import compliance  # noqa: E402


def test_shipped_overlay_is_clean():
    assert compliance.violations() == []


def test_gate_catches_both_rule_classes():
    probs = compliance.violations([
        ("t1", "Come, Shindou Hikaru. Play me!"),
        ("t2", "Ask Tsitsui Kimihiro first."),
    ])
    assert len(probs) == 2
    assert "JP name order" in probs[0] and "Avoid spelling" in probs[1]


def test_western_order_is_not_a_violation():
    assert compliance.violations([("t1", "Hikaru Shindou and Akira Touya")]) == []
