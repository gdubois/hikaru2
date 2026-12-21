"""LLM-vision non-regression gate (pytest, marker `vision`).

Deselected by default (pytest.ini addopts). Required before every release:
  1. python3 -X utf8 tools/vision_gate.py          # shoot every tour screen (EN)
  2. eval: %load "work/vision_run.py"               # judge_batch over the shots
  3. python3 -m pytest -m vision                     # this test
The test pins freshness: the report must name the CURRENT build's SHA-1 and
every judged screen must PASS. A stale report (older build) fails, so a
release cannot ship on a vision run from a previous ROM.
"""
import hashlib
import os

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "work", "qa", "vision", "report.tsv")
BUILD = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")


@pytest.mark.vision
def test_vision_gate_report_fresh_and_passing():
    assert os.path.exists(REPORT), (
        "no vision report - run tools/vision_gate.py then eval %load "
        "work/vision_run.py before releasing")
    assert os.path.exists(BUILD), "no English build - run build.py first"
    with open(BUILD, "rb") as fh:
        sha = hashlib.sha1(fh.read()).hexdigest()
    lines = [ln.split("\t") for ln in open(REPORT, encoding="utf-8").read().splitlines() if ln]
    assert lines[0] == ["# build_sha1", sha], (
        "vision report is for build %s, current build is %s - re-run the "
        "vision gate" % (lines[0][1] if lines else "?", sha))
    assert lines[1] == ["screen", "verdict", "detail"]
    rows = lines[2:]
    assert rows, "vision report has no judged screens"
    bad = [r[0] for r in rows if r[1] != "PASS"]
    assert not bad, "vision FAIL: %s (see %s)" % (", ".join(bad), REPORT)
