"""tools/enwidth.py width math + the batch gates: no duplicate slots in
text/EN/slots.tsv, and 0 over-budget lines inside the opponent-dialogue
block (docs/style-guide.md field-width rule)."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import enwidth  # noqa: E402

ROOT = os.path.join(HERE, "..")


def test_columns_per_char():
    assert enwidth.cols("ABC a0.") == 7  # ASCII = 1 each
    assert enwidth.cols("％3d") == 4  # fullwidth percent = 2, "3d" = 2
    assert enwidth.cols("%3d") == 3  # sprintf token counts verbatim
    assert enwidth.cols("さあ、") == 6  # kana + fullwidth comma = 2 each
    assert enwidth.cols("ﾜﾔ ｵﾁ") == 5  # halfwidth kana = 1, space = 1
    assert enwidth.cols("①♪～△Д") == 10  # control pictographs = 2 each


def test_line_split_at_break():
    assert enwidth.lines("あ↓い") == ["あ", "い"]
    assert enwidth.lines("one line") == ["one line"]
    assert enwidth.lines("a↓") == ["a", ""]


def test_no_duplicate_slots():
    slots = []
    for line in open(os.path.join(ROOT, "text", "EN", "slots.tsv"), encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            slots.append(int(line.split("\t", 1)[0], 0))
    assert len(slots) == len(set(slots)), "duplicate slot in slots.tsv"


def test_inline_stream_surfaces_fit_their_boxes():
    """pass-18 story/commentary bubble = 26 cells a line, lesson label box = 10
    cells; slots outside the script-stream range keep the JP-line proxy."""
    assert enwidth.surface(0x702E48) == (26, None)   # story bubble
    assert enwidth.surface(0x7A774C) == (10, None)   # in-stream lesson title
    assert enwidth.surface(0x750B50) == (10, 3)      # label-table row
    assert enwidth.surface(0x1BAD0) == (None, None)  # low-ROM code literal
    bad = [r for r in enwidth.audit(os.path.join(ROOT, "text"),
                                    os.path.join(ROOT, "text", "EN", "slots.tsv"),
                                    0x700000, 0x7DFFFF, inline=True) if r[3]]
    assert not bad, "\n".join(f"0x{s:06X} {p}" for s, _, _, p in bad)

# The opponent-dialogue block, exactly as pass-10 names it, plus the record
# streams whose strings live inside it. Batch-1 tables that also fall in the
# numeric range are NOT included: their lines predate this gate and several
# are proven on screen (nigiri lines, match-setup options).
BLOCK_TABLES = """6B26A0 6B2EB0 6B37F0 6B4260 6B4BA0 6B53F0 6B5CC0 6B6570 6B6CE0 6B7450
6B7B90 6B8320 6BA730 6BAE70 6BB5C0 6BBD10 6BC440 6BCB60 6BCB74 6BCB78 6BD2C0 6BD2E4
6BD9E0 6BE1C0 6BE910 6BF7A0 6BFF10 6C0700 6C0E70 6C1580 6C15A8 6C15AC 6C1CA0 6D7774
6D7B28 6DE454 6DE47C""".split()


def test_dialogue_block_within_budget():
    slots = set()
    for t in BLOCK_TABLES:
        for line in open(os.path.join(ROOT, "text", t + ".tsv"), encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) >= 5 and c[0] in ("ptr", "rec") and c[1]:
                slots.add(int(c[1], 16))
    bad = [r for r in enwidth.audit(os.path.join(ROOT, "text"),
                                    os.path.join(ROOT, "text", "EN", "slots.tsv"))
           if r[3] and r[0] in slots]
    assert not bad, "\n".join(f"0x{s:06X} {p}" for s, _, _, p in bad)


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


def test_tutorial_block_within_budget():
    slots = set()
    for t in TUTORIAL_TABLES:
        for line in open(os.path.join(ROOT, "text", t + ".tsv"), encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) >= 5 and c[0] in ("ptr", "rec") and c[1]:
                slots.add(int(c[1], 16))
    bad = [r for r in enwidth.audit(os.path.join(ROOT, "text"),
                                    os.path.join(ROOT, "text", "EN", "slots.tsv"))
           if r[3] and r[0] in slots]
    assert not bad, "\n".join(f"0x{s:06X} {p}" for s, _, _, p in bad)
    # every slot of the block carries an overlay line
    # (0x75C604 aside: batch 1 already put "No" there)
    overlaid = {r[0] for r in enwidth.audit(os.path.join(ROOT, "text"),
                                            os.path.join(ROOT, "text", "EN", "slots.tsv"))}
    missing = sorted(slots - overlaid)
    assert not missing, f"block slots with no EN line: {[hex(s) for s in missing]}"

# The match-result band (pass 28): every inline row below 0x100000 - the result-word
# pool (016EF4), the rank-record rows (02DC8C), the game-record rows (0357E0), the
# standings, setup and file-list tables. Widths measured on the cold result screen
# (tools/routes/freeplay_resign.txt, shot f7800). LOW_KEEP is the sanctioned
# remainder: format/padding strings the engine composes itself, the full-width digit
# and dash glyph tables, and the name-entry keyboard palette (kana / symbol sets).
LOW_KEEP = """011E2C 011F18 011FFC 017184 01AD6C 029DA0 029E28 02DC90 02DD38 031864
031904 031BE8 0357E0 035ACC 036FE0 03707C 03733C 0434AC 080FD0 080FD4 080FD8""".split()


def test_low_band_result_words_within_budget():
    slots = set()
    for path in sorted(glob.glob(os.path.join(ROOT, "text", "0*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) >= 5 and c[0] == "inline" and c[1]:
                slots.add(int(c[1], 16))
    rows = enwidth.audit(os.path.join(ROOT, "text"),
                         os.path.join(ROOT, "text", "EN", "slots.tsv"))
    bad = [r for r in rows if r[3] and r[0] in slots]
    assert not bad, "\n".join(f"0x{s:06X} {p}" for s, _, _, p in bad)
    missing = {f"{s:06X}" for s in slots} - {f"{r[0]:06X}" for r in rows}
    assert missing == set(LOW_KEEP), f"low-band rows with no EN line: {sorted(missing)}"
    # the result-line colour word keeps its trailing space: a 1-byte fragment
    # swallows the fragment that follows it on screen
    en = {r[0]: r[2] for r in rows}
    assert en[0x017058] == "B " and en[0x01705C] == "+Res"
