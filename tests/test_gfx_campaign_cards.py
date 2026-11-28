"""Pass 71: the campaign story's scene-transition place cards.

The family is 16 standalone HG02+HG05 OBJ pairs (0x98ECF8-0x992E48) all loading into the
same strip slots 0x380-0x3BF; 2 ship live via g15 (pass 58). 12 more are painted here -
ROM-proven only, no live frame is reachable (the scene cursor warp half-loads: pass 71
probe + work/gfx/sweep/CARDS.md). Pins: the shipped stage is EXACTLY what
`gfx_hg05plate` regenerates from the SPEC (which raises if a word does not fit its JP
canvas), and every written byte stays inside the 12 pairs' own payload spans - the two
live g15 cards and everything else are byte-identical.

Render proof (screen-order card view): tools/gfx_cardview.py on the scratch ROM,
work/gfx/p71/cards_cmp.png.
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "shared", "tools"))

import gfxpatch  # noqa: E402
import hg05      # noqa: E402
from audit import gfx_stages  # noqa: E402
import gfx_hg05plate  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)
BASE = open(ROM, "rb").read()

STAGE = "patches/gfx_campaign_cards.tsv"
PAIRS = (0x98ECF8, 0x98F1E8, 0x98F6D8, 0x98FC48, 0x991518, 0x9917E8,
         0x9919A8, 0x991B68, 0x992078, 0x9924D8, 0x9927A8, 0x992C08)


def payload_runs(pair):
    _, rel, _, do = hg05.parse(BASE, pair)
    return [(do + off, ln) for off, ln in rel]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    assert STAGE in gfx_stages(), f"{STAGE} must sit in build.py's GFX_STAGES"
    out = str(tmp_path_factory.mktemp("cards") / "patched.gba")
    gfxpatch.patch(ROM, os.path.join(ROOT, STAGE), out)
    return open(out, "rb").read()


def test_writes_stay_inside_the_twelve_pairs(built):
    windows = [run for p in PAIRS for run in payload_runs(p)]
    moved = [a for a in range(len(BASE)) if BASE[a] != built[a]]
    assert moved, "the stage painted nothing"
    assert all(any(lo <= a < lo + ln for lo, ln in windows) for a in moved), \
        "the stage wrote outside the twelve card pairs' payload spans"


def test_shipped_stage_is_what_the_tool_regenerates(tmp_path):
    words = {p: list(gfx_hg05plate.SPEC[p]) for p in PAIRS}
    assert all(len(w) == 1 for w in words.values()), "one word per card pair"
    args = [sys.executable, "-X", "utf8", "tools/gfx_hg05plate.py", ROM]
    for p in PAIRS:
        args += ["--pair", hex(p)]
    tsv = str(tmp_path / "regen.tsv")
    args += ["--out", str(tmp_path / "s.gba"), "--tsv", tsv]
    assert subprocess.run(args, cwd=ROOT, capture_output=True).returncode == 0
    shipped = [ln.split("\t")[0] for ln in open(os.path.join(ROOT, STAGE))
               if ln.strip() and not ln.startswith("#")]
    regen = [ln.split("\t")[0] for ln in open(tsv) if ln.strip() and not ln.startswith("#")]
    assert shipped == regen, "stage offsets drifted from the SPEC"
    for a, b in zip(open(os.path.join(ROOT, STAGE)), open(tsv)):
        assert a == b, f"row mismatch: {a.split(chr(9))[0]}"


def test_cards_are_declared_with_white_ink():
    for p in PAIRS:
        assert gfx_hg05plate.INK[p] == 15, f"pair {p:#x}: the strip family is white ink 15"
