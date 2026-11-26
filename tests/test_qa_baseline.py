"""The battery baseline machinery in tools/qa_shots.py: TSV parse/write roundtrip, the
row-by-row compare, and the diff bbox. Synthetic rows and tiny PIL images only - no
emulator, no ROM (the battery itself is the coordinator run, AGENTS.md).
"""
import os
import sys

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import qa_shots as qs  # noqa: E402


def row(name, frame=100, n=0, x0=0, x1=0, y0=0, y1=0):
    return {"screen": name, "frame": frame, "diff_px": n, "x0": x0, "x1": x1, "y0": y0, "y1": y1}


def test_tsv_roundtrip(tmp_path):
    rows = [row("boot"), row("collection", 5700, 1482, 143, 216, 24, 76)]
    p = str(tmp_path / "b.tsv")
    qs.save_baseline(rows, p)
    assert qs.load_baseline(p) == rows


def test_bad_tsv_rejected(tmp_path):
    p = tmp_path / "b.tsv"
    p.write_text("screen\tframe\nboot\t100\t0\t0\t0\t0\t0\n")
    with pytest.raises(AssertionError):
        qs.load_baseline(str(p))
    p.write_text("\t".join(qs.COLS) + "\nboot\t100\t0\n")
    with pytest.raises(AssertionError):
        qs.load_baseline(str(p))


def test_identical_rows_compare_clean():
    rows = [row("boot"), row("collection", 5700, 1482, 143, 216, 24, 76)]
    assert qs.compare(rows, [dict(r) for r in rows]) == []


def test_count_and_bbox_flips_detected():
    base = [row("collection", 5700, 1482, 143, 216, 24, 76), row("boot")]
    assert qs.compare([row("collection", 5700, 1483, 143, 216, 24, 76), row("boot")], base) == [
        "collection  BASELINE DIFF   1482 px x[143,216] y[24,76] -> RUN DIFF   1483 px x[143,216] y[24,76]"]
    out = qs.compare([row("collection", 5700, 1482, 143, 217, 24, 76), row("boot")], base)
    assert len(out) == 1 and "x[143,217]" in out[0]
    assert len(qs.compare([row("collection", 5701, 1482, 143, 216, 24, 76), row("boot")], base)) == 1
    assert len(qs.compare([row("collection", 5700, 0, 0, 0, 0, 0), row("boot")], base)) == 1


def test_new_and_missing_screens():
    out = qs.compare([row("boot"), row("new_screen")], [row("boot"), row("gone")])
    assert any("NEW" in ln and "new_screen" in ln for ln in out)
    assert any("MISSING" in ln and "gone" in ln for ln in out)


def test_diff_stats_counts_and_bboxes(tmp_path):
    a = np.zeros((4, 4, 3), np.uint8)
    b = a.copy()
    b[0, 1] = b[2, 3] = 255  # pixels at x=1 y=0 and x=3 y=2
    pa, pb = str(tmp_path / "a.png"), str(tmp_path / "b.png")
    Image.fromarray(a).save(pa)
    Image.fromarray(b).save(pb)
    assert qs.diff_stats(pa, pb) == dict(diff_px=2, x0=1, x1=3, y0=0, y1=2)
    assert qs.diff_stats(pa, pa) == dict(diff_px=0, x0=0, x1=0, y0=0, y1=0)
