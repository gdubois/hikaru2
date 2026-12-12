"""textfit.py logic tests: width math, line counting, per-kind classification."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from textfit import classify, hw, seg_lines, stream_ceilings  # noqa: E402

ARROW = "\u2193"


def test_hw_mixed_width():
    assert hw("abc") == 3
    assert hw("黒が") == 4                      # fullwidth = 2 cells
    assert hw("White△") == 7                    # △ (U+25B3) fullwidth
    assert hw("Ａ～Ｃ") == 6                     # fullwidth latin + tilde


def test_seg_lines_wraps_and_empty():
    assert seg_lines("Where may Black not play", 22) == 2   # 24 cells -> 2
    assert seg_lines("a" + ARROW + "b", 22) == 2            # ↓ = forced line
    assert seg_lines("a" + ARROW + ARROW + "b", 22) == 3    # empty seg keeps a line
    assert seg_lines("Which side is winning?", 22) == 1     # 22 cells fits exactly


def test_exercise_classes():
    # 4 lines in a 3-line box clips.
    cls, enl, w = classify("x" * 90, "aa" + ARROW + "bb" + ARROW + "cc" + ARROW + "dd", 2, "ex", 22, 30, 19)
    assert (cls, enl) == ("CLIP", 4)
    # a 24-cell segment hard-wraps mid-word at 22.
    cls, _, w = classify("短", "Where may Black not play", 3, "ex", 22, 30, 19)
    assert (cls, w) == ("MIDWORD", 24)
    # 22-cell single segment: fine as a problem line, clips as a choice.
    cls, _, w = classify("短", "Now it is White's turn", 1, "ex", 22, 30, 19)
    assert (cls, w) == ("CHOICE?", 22)
    cls, _, _ = classify("短", "Black's turn again", 1, "ex", 22, 30, 19)
    assert cls is None


def test_story_classes():
    # story paginates: extra lines are PAGE+ informational, not CLIP.
    cls, enl, _ = classify("黒" * 6, "one" + ARROW + "two" + ARROW + "three" + ARROW + "four", 3, "story", 22, 30, 19)
    assert (cls, enl) == ("PAGE+", 4)
    # 31-cell segment exceeds the 30-cell story wrap.
    cls, _, w = classify("黒" * 8, "a" * 31, 4, "story", 22, 30, 19)
    assert (cls, w) == ("MIDWORD", 31)
    # 30 fits exactly.
    cls, _, _ = classify("黒" * 8, "a" * 30, 4, "story", 22, 30, 19)
    assert cls is None


def test_stream_ceilings(tmp_path):
    (tmp_path / "AAAA.tsv").write_text(
        "inline\t0x100\t0x80\tDEAD\t短いうち\n", encoding="utf-8")
    (tmp_path / "BBBB.tsv").write_text(
        "inline\t0x200\t0x80\tDEAD\t" + "黒" * 40 + "\n", encoding="utf-8")
    ceil = stream_ceilings({"0x100": ("AAAA.tsv", "短いうち"),
                            "0x200": ("BBBB.tsv", "黒" * 40)}, 22)
    assert ceil == {"AAAA.tsv": 1, "BBBB.tsv": 4}   # 80 cells / 22 -> 4 lines