"""Pass 223: footer/hint printers must advance ASCII by 8 px, not 5 px.

The 0x40DF0 layout routine advances ASCII chars by obj+0xCE/2 (0x40FD0-0x40FD8)
and fullwidth chars by obj+0xCC (0x40F5E-0x40F78). Every descriptor with
CA=1, CC=10, CE=10 (the strict scan in the pass entry) therefore printed JP
fullwidth text cleanly (advance 10) but sheared EN ASCII text (advance 5 into
8px glyph tiles: each glyph overwrote the previous glyph's right stem - vision:
options footer "Gen?er / Sex", m+e -> n). patches/code_footeradvance.tsv sets
CE 10 -> 16 (advance 8 = glyph width) at all 17 sites.

The pass-222 addendum mislabeled the field as obj+0xC8 (box width 16); C8/CC
edits were vision-tested with no effect. This test pins the stage so a future
"cleanup" cannot silently restore the shear, and pins that the build actually
applies it (the built ROM carries 1000 at every site, base ROM carries 0a00).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "rom", "Hikaru no Go 2 (Japan).gba")
BUILT = os.path.join(REPO, "build", "Hikaru no Go 2 (English).gba")
STAGE = os.path.join(REPO, "patches", "code_footeradvance.tsv")

# descriptor +0xA addresses (decimal stage offsets), one per CE=10 site
EXPECTED = [7105546, 7135754, 7159126, 7161478, 7175254, 7277134, 7280062,
            7290518, 7290598, 7296050, 7308986, 7309098, 7309306, 7309338,
            7309402, 7309562, 7332058]


def _rows():
    rows = []
    for line in open(STAGE, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        rows.append((int(off), old, new))
    return rows


def test_stage_shape():
    rows = _rows()
    assert [r[0] for r in rows] == EXPECTED
    assert all(old == "0a00" and new == "1000" for _, old, new in rows)


def test_base_and_built_bytes():
    if not (os.path.exists(BASE) and os.path.exists(BUILT)):
        import pytest
        pytest.skip("base/built ROM missing")
    base = open(BASE, "rb").read()
    built = open(BUILT, "rb").read()
    for off, _, _ in _rows():
        assert base[off:off + 2] == bytes.fromhex("0a00"), hex(off)
        assert built[off:off + 2] == bytes.fromhex("1000"), hex(off)
