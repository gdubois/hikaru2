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
    assert len(rows) == 7396
    assert hashlib.sha256(blob.encode()).hexdigest() == \
        "cad846816114cdd282760783cf691f776f2b4cf7ba3dac1c8cdc0562efe336b8"  # 2026-12-21 pass 225: survival panel formats - %s路盤 x4 -> "%s-board", %s子・ x2 -> "%s stones " (trailing space preserved); 7396 rows, grammar unchanged. Pass 233: the %d unpadding experiment for 0x013FE4 was reverted - the counters fragment is format-independent (pass 233).


def test_options_footer_leading_space():
    """The options-screen footer (0x6FE8A8/0x6FE9A4) draws at a fixed start one
    narrow char left of x=0 (measured: every string loses its first char, rest
    intact), so both slots carry a leading space; without it the settled
    options screen reads 'nder & Name'. Cold-boot proven on scratch_footer3."""
    en = dict(read_slots(SLOTS))
    assert en[0x6FE8A8] == " Gender / Sex"
    assert en[0x6FE9A4] == " Gender / Sex"



def test_name_table_fits_the_plate_composer():
    """Name table 0x6873E4 feeds the name-plate composer, which indexes a 10-row
    plate-spec table: past 10 characters it resolves to a cells = 0 block and draws
    NOTHING (passes 83/84). The character entries must stay <= 10 characters; the two
    staff-credit pool slots are text (the credits list), never plate-fed, and keep
    their full romanised names."""
    en = dict(read_slots(SLOTS))
    for slot in range(0x6873E4, 0x687430, 4):
        if slot in (0x687418, 0x687424):  # staff credits (batch-3c ruling)
            continue
        v = en.get(slot)
        if v is not None:
            assert len(v) <= 10, "0x%06X %r blanks its name plate" % (slot, v)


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
    assert len(LOW_KEEP) == 22 and len(set(LOW_KEEP)) == 22
    assert len(BLOCK_TABLES) == 37 and len(set(BLOCK_TABLES)) == 37
    assert len(TUTORIAL_TABLES) == 53 and len(set(TUTORIAL_TABLES)) == 53
    assert LOW_KEEP[:3] == ["011E2C", "011F18", "011FFC"]
