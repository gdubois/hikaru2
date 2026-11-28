"""tools/slots.py - the EN overlay grammar, pinned. Pass 39 folded four
hand-copied parsers (textins, enwidth, g1align, test_enwidth) into `read_slots`;
this file is what makes that move provably bit-identical: a full-file parse
snapshot of text/EN/slots.tsv, the pass-28 trailing-space rows, and the
comment / blank / duplicate rules."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

from slots import BLOCK_TABLES, LOW_KEEP, TUTORIAL_TABLES, read_slots  # noqa: E402

ROOT = os.path.join(HERE, "..")
SLOTS = os.path.join(ROOT, "text", "EN", "slots.tsv")


def test_overlay_parse_snapshot():
    """Every (slot, value) row of the shipped overlay, hashed. Any drift in the
    grammar - a comment rule, the tab split, a stripped space - changes this."""
    rows = read_slots(SLOTS)
    blob = "\n".join(f"{slot}\t{value!r}" for slot, value in rows)
    assert len(rows) == 7299
    assert hashlib.sha256(blob.encode()).hexdigest() == \
        "d3606cbfb39d53b8e01bdfb6e6c4512249393a0f9f9a9d3e26c28d743a5a3658"  # 2026-11-28: default name -> HIKARU, 洪秀英 -> Suyong Hong (pass 75)


def test_values_keep_their_own_spaces():
    """Pass 28: the engine copies result fragments in halfwords, so the colour
    word ships as `B ` and a 1-byte fragment must not swallow `+Res`."""
    en = dict(read_slots(SLOTS))
    assert en[0x017058] == "B " and en[0x01705C] == "+Res"


def test_comment_blank_and_duplicate_rows(tmp_path):
    path = str(tmp_path / "s.tsv")
    open(path, "w", encoding="utf-8").write(
        "# comment\n"
        "\n"
        " \t \n"                      # whitespace-only: skipped, not a slot
        "0x6FB608\tYes\n"
        "0x6FB60C\tNo \n"             # base-0 slot; the value's space survives
        "0x0012\tB \t C\n"            # the value keeps its own tabs
        "0x12\tdup\n"                 # duplicate slot stays a row of its own
    )
    assert read_slots(path) == [
        (0x6FB608, "Yes"), (0x6FB60C, "No "), (0x12, "B \t C"), (0x12, "dup")]


def test_sanctioned_sets_moved_verbatim():
    """The three batch lists kept their ids and membership when they moved out of
    tests/test_enwidth.py (pass-28 names LOW_KEEP as the sanctioned remainder)."""
    assert len(LOW_KEEP) == 21 and len(set(LOW_KEEP)) == 21
    assert len(BLOCK_TABLES) == 37 and len(set(BLOCK_TABLES)) == 37
    assert len(TUTORIAL_TABLES) == 53 and len(set(TUTORIAL_TABLES)) == 53
    assert LOW_KEEP[:3] == ["011E2C", "011F18", "011FFC"]
