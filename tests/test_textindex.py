"""docs/text-index.tsv is the one catalogue of every text target in the patch; it must
stay in step with the shipped gfx stages, and docs/text-index.md must be its current view."""
import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import textindex  # noqa: E402


def test_index_agrees_with_the_stages():
    assert textindex.check() == []


def test_markdown_view_is_current():
    with open(textindex.MD, encoding="utf-8") as f:
        committed = f.read()
    assert committed == textindex.md(), "regenerate: python3 tools/textindex.py --md"


def test_layered_stage_chains_against_its_predecessor():
    """code_drawerfix rewrites the cave code_pillunshear wrote, so e18's range
    legitimately overlaps e16's; the reverse order is not a chain."""
    assert textindex.chains("patches/code_drawerfix.tsv", "patches/code_pillunshear.tsv",
                            0x1BDA04, 0x1BDA04 + 0x274, 0x1BDA04, 0x1BDA04 + 0x274)
    assert not textindex.chains("patches/code_pillunshear.tsv", "patches/code_drawerfix.tsv",
                                0x1BDA04, 0x1BDA04 + 0x274, 0x1BDA04, 0x1BDA04 + 0x274)


def test_probes_can_record_findings(tmp_path):
    """--found updates a row in place, keeps the column count, and rolls back a write
    that would leave the catalogue disagreeing with the shipped stages."""
    head, seeded = textindex.load()
    if not seeded:
        pytest.skip("the catalogue is empty until Phase 1 records targets (docs/text-index.tsv)")
    if not any(r["id"] == "gfx.hud.tsumoji" for r in seeded):
        pytest.skip("the probe fixture uses game 1's stage ids; its gate is ../hikaru")
    src = tmp_path / "index.tsv"
    with open(textindex.TSV, encoding="utf-8") as f:
        original = f.read()
    src.write_text(original, encoding="utf-8")
    textindex.found("gfx.hud.tsumoji", {"palette": "7", "notes": "probed again"},
                    path=str(src))
    head, rows = textindex.load(str(src))
    row = [r for r in rows if r["id"] == "gfx.hud.tsumoji"][0]
    assert row["palette"] == "7" and row["notes"] == "probed again"
    assert all(len(r) == len(head) for r in rows)
    assert textindex.check(str(src)) == []
    kept = src.read_text(encoding="utf-8")
    try:
        textindex.found("gfx.hud.tsumoji", {"ranges": "0x4FEC74+0x200"}, path=str(src))
    except SystemExit:
        pass
    else:
        raise AssertionError("a range overlapping another row's was accepted")
    assert src.read_text(encoding="utf-8") == kept
    assert textindex.check(str(src)) == []