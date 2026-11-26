"""gfx_hg05plate repaints the OBJ label bars of every HG02+HG05 label pair in its SPEC table
(pass 15: the in-match SELECT menu; pass 19: the main-menu mode bars, the mode-entry bars, the
management submenu bars, the options bars). Pins the pipeline: the swap is in-place (only bytes
inside the record's run move), palette-safe (every ink index is one the JP glyphs already used),
the emitted stage reproduces the patched ROM exactly through gfxpatch, and the shipped
`patches/gfx_*.tsv` stages still match the SPEC table (docs/re/graphics.md §Redraw pipeline).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg05plate as gp  # noqa: E402
import gfxpatch   # noqa: E402
import hg05       # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")


def run_window(pair):
    """(lo, hi) of the pair's HG05 tile-data window in the base ROM."""
    _, rel, _, do = hg05.parse(BASE, pair)
    return do, do + sum(ln for _, ln in rel)


@pytest.mark.parametrize("pair", sorted(set(gp.SPEC) | set(gp.TOGGLES)))
def test_swap_is_in_place_and_palette_safe(pair, tmp_path):
    rom = bytearray(BASE)
    runs, changed = gp.repaint(rom, pair)
    lo, hi = run_window(pair)
    # 1. every moved byte lies inside the record's tile run (no repointing, same size)
    assert all(lo <= a < hi for a in changed), "swap must stay inside the HG05 run"
    # 2. palette-safe: each new byte's nibbles are indices the JP run already used
    jp_idx = {v >> s & 15 for v in BASE[lo:hi] for s in (0, 4)}
    for a, v in changed.items():
        for s in (0, 4):
            assert (v >> s) & 15 in jp_idx, f"new index at {a:#x} not in the JP palette"
    # 3. every bar in the SPEC row drew ink
    assert any(changed.values()), f"pair {pair:#x} painted nothing"
    # 4. the emitted stage round-trips: gfxpatch reproduces the patched ROM byte-for-byte
    tsv = tmp_path / "stage.tsv"
    off = min(changed)
    data = bytes(changed[a] for a in range(off, max(changed) + 1))
    orig = BASE[off:off + len(data)]
    tsv.write_text(f"0x{off:06X}\t{orig.hex()}\t{data.hex()}\n", encoding="ascii")
    out = tmp_path / "patched.gba"
    gfxpatch.patch(ROM, str(tsv), str(out))
    assert out.read_bytes() == bytes(rom), "stage must reproduce gfx_hg05plate's patch exactly"


def test_shipped_stages_still_match_the_spec():
    """The build's gfx stages must be exactly what the SPEC table paints today."""
    built = bytearray(BASE)
    for stage in gfx_stages():
        for row in open(os.path.join(ROOT, stage), encoding="utf-8"):
            if not row.strip() or row.startswith("#"):
                continue
            off, old, new = row.rstrip("\n").split("\t")
            off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
            assert built[off:off + len(old)] == old, f"stage drift at {off:#x}"
            built[off:off + len(new)] = new
    painted = bytearray(BASE)
    for pair in sorted(set(gp.SPEC) | set(gp.TOGGLES)):
        gp.repaint(painted, pair)
    for pair in sorted(set(gp.SPEC) | set(gp.TOGGLES)):
        lo, hi = run_window(pair)
        assert built[lo:hi] == painted[lo:hi], (
            f"pair {pair:#x}: regenerate its patches/*.tsv from SPEC (tools/gfx_hg05plate.py)")
