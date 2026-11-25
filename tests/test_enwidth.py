"""tools/enwidth.py width math + the batch gates: no duplicate slots in
text/EN/slots.tsv, and 0 over-budget lines inside the opponent-dialogue
block (docs/style-guide.md field-width rule)."""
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
