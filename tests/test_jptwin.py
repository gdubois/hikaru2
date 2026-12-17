"""No text pointer may still aim at Japanese (pass 88). The table/record passes
claim each string once, so the slots that reach it from elsewhere are invisible to
them; tools/jptwin.py finds those and this pins that none are left."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import jptwin  # noqa: E402

# Deliberate Japanese: the three bullet/blank rows in slots.py's LOW_KEEP (width
# class) and the name-entry keyboard keys (rulings 13/23 keep that panel JP;
# 0x036FB4 is the hiragana palette row the pass-158 string_start relaxation
# claimed from the same table).
SANCTIONED = {0x029DA0, 0x029E28, 0x036FB4, 0x036FE0, 0x6875F0, 0x6875F4}


def test_no_pointer_left_on_japanese():
    ready, miss = jptwin.leftovers(open(jptwin.BASE, "rb").read())
    assert ready == [], "repoint these slots: %s" % [(hex(s), v) for s, _, v in ready]
    assert {slot for slot, _ in miss} == SANCTIONED
