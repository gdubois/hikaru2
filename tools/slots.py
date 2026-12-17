#!/usr/bin/env python3
"""slots.py - the EN overlay grammar (`text/EN/slots.tsv`) and the sanctioned
batch sets, in one place.

Grammar (pass 10 on): a data line is `slot<TAB>english`; a line that is empty
after stripping, or starts with `#`, is a comment. The value keeps its OWN
trailing spaces: the engine copies the result fragments in halfwords, so the
pass-28 colour word must ship as `B ` / `W ` (pass 28 - the rule was hand-copied
in tools/textins.py, tools/enwidth.py, tools/g1align.py and tests/test_enwidth.py
until pass 39 folded them into `read_slots`).
"""


def read_slots(path):
    """[(slot_offset, value)] from one override TSV, in file order.

    `slot_offset` is the ROM offset of the 4-byte pointer slot (the file writes
    `0x…`, read with base 0). Duplicate slots are KEPT as separate rows -
    `enwidth.audit` reports them and `test_no_duplicate_slots` gates on them.
    Only the line-ending `\\r\\n` is stripped; nothing inside the value is.
    """
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        slot, value = line.rstrip("\r\n").split("\t", 1)
        out.append((int(slot, 0), value))
    return out


# The opponent-dialogue block, exactly as pass-10 names it, plus the record
# streams whose strings live inside it. Batch-1 tables that also fall in the
# numeric range are NOT included: their lines predate this gate and several
# are proven on screen (nigiri lines, match-setup options).
BLOCK_TABLES = """6B26A0 6B2EB0 6B37F0 6B4260 6B4BA0 6B53F0 6B5CC0 6B6570 6B6CE0 6B7450
6B7B90 6B8320 6BA730 6BAE70 6BB5C0 6BBD10 6BC440 6BCB60 6BCB74 6BCB78 6BD2C0 6BD2E4
6BD9E0 6BE1C0 6BE910 6BF7A0 6BFF10 6C0700 6C0E70 6C1580 6C15A8 6C15AC 6C1CA0 6D7774
6D7B28 6DE454 6DE47C""".split()

# The tutorial / analysis block of english batch 2b (pass 13): the
# problem-course choice lists, the 46 problem-course result and analysis
# tables, the life-and-death tutorial commentary stream, the life-and-death
# status words, the BG effect-line names and the FX asset names of pass 14
# (6F7320 - name fields measure 8 cells on the effect-editor list box).
TUTORIAL_TABLES = """75C600 75C618 75C640 75D120 75D8A0 75DFF0 75E460 75F3A0 760770 760E20 762000
763640 764040 764A00 764E00 765490 7661E0 768D10 769C60 76B400 76C0D0 76CFE0 76DB40
76E970 76F070 76FE40 770740 771600 771CC0 772EA0 7736F0 774460 774D20 775990 7760D0
7769B0 777180 777BB0 7781A0 778930 779600 77A230 77AEE0 77BB10 77C730 77D450 77E2A0
77F0B0 77FDE0 7BEC10 7BECC4 6F74C4 6F7320""".split()

# The match-result band (pass 28): every inline row below 0x100000 - the result-word
# pool (016EF4), the rank-record rows (02DC8C), the game-record rows (0357E0), the
# standings, setup and file-list tables. Widths measured on the cold result screen
# (tools/routes/freeplay_resign.txt, shot f7800). LOW_KEEP is the sanctioned
# remainder: format/padding strings the engine composes itself, the full-width digit
# and dash glyph tables, and the name-entry keyboard palette (kana / symbol sets).
LOW_KEEP = """011E2C 011F18 011FFC 017184 01AD6C 029DA0 029E28 02DC90 02DD38 031864
031904 031BE8 0357E0 035ACC 036FB4 036FE0 03707C 03733C 0434AC 080FD0 080FD4 080FD8""".split()
