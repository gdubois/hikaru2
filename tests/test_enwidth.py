"""tools/enwidth.py width math + the batch gates: no duplicate slots in
text/EN/slots.tsv, and 0 over-budget lines inside the opponent-dialogue
block (docs/style-guide.md field-width rule)."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import enwidth  # noqa: E402
from slots import BLOCK_TABLES, LOW_KEEP, TUTORIAL_TABLES, read_slots  # noqa: E402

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
    slots = [s for s, _ in read_slots(os.path.join(ROOT, "text", "EN", "slots.tsv"))]
    assert len(slots) == len(set(slots)), "duplicate slot in slots.tsv"


def test_inline_stream_surfaces_fit_their_boxes():
    """pass-103 story/commentary bubble = 30 cells a line, lesson label box = 10
    cells; slots outside the script-stream range keep the JP-line proxy."""
    assert enwidth.surface(0x702E48) == (30, None)   # story bubble
    assert enwidth.surface(0x7A774C) == (10, None)   # in-stream lesson title
    assert enwidth.surface(0x750B50) == (10, 3)      # label-table row
    assert enwidth.surface(0x1BAD0) == (None, None)  # low-ROM code literal
    bad = [r for r in enwidth.audit(os.path.join(ROOT, "text"),
                                    os.path.join(ROOT, "text", "EN", "slots.tsv"),
                                    0x700000, 0x7DFFFF, inline=True) if r[3]]
    assert not bad, "\n".join(f"0x{s:06X} {p}" for s, _, _, p in bad)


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


def test_nameplate_band_is_ten_cells():
    """pass-100: the name-plate table (0x6873E4..0x687400) feeds the plate
    composer, which draws at most 10 characters no matter what the JP proxy
    measures (pass-83). Pinned so a LOW_FIELDS edit cannot silently drop or
    widen the band."""
    for slot in (0x6873E4, 0x6873E8, 0x687400):
        assert enwidth.lowfield(slot) == 10, hex(slot)


def test_whole_corpus_within_budget():
    """pass-100: every overlaid slot in both audit modes - the W/B expansion and
    wrap fixes left the whole EN overlay inside its field budgets, agreeing with
    the `enwidth.py --en text/EN/slots.tsv` (and `--inline`) CLI gate."""
    en_path = os.path.join(ROOT, "text", "EN", "slots.tsv")
    text_dir = os.path.join(ROOT, "text")
    for inline in (False, True):
        bad = [r for r in enwidth.audit(text_dir, en_path, inline=inline) if r[3]]
        assert not bad, "inline=%s: %s" % (
            inline, "\n".join("0x%06X %s" % (s, p) for s, _, _, p in bad))
