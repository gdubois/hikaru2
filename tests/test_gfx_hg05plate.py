"""gfx_hg05plate repaints the in-match menu bars from the HG02+HG05 label pair at 0xB736CC.
Pins the pass-15 pipeline: the swap is in-place (only bytes inside the record's run move),
palette-safe (every ink index is one the JP glyphs already used), and the emitted stage
reproduces the patched ROM exactly through gfxpatch (docs/re/graphics.md §Redraw pipeline).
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

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

PAIR = 0xB736CC
BASE = open(ROM, "rb").read()


def test_swap_is_in_place_and_palette_safe(tmp_path):
    rom = bytearray(BASE)
    runs, changed = gp.repaint(rom, PAIR)
    _, rel, _, do = hg05.parse(BASE, PAIR)
    lo, hi = do, do + sum(ln for _, ln in rel)
    # 1. every moved byte lies inside the record's tile run (no repointing, same size)
    assert all(lo <= a < hi for a in changed), "swap must stay inside the HG05 run"
    # 2. palette-safe: each new byte's nibbles are indices the JP run already used
    jp_idx = {v >> s & 15 for v in BASE[lo:hi] for s in (0, 4)}
    for a, v in changed.items():
        for s in (0, 4):
            assert (v >> s) & 15 in jp_idx, f"new index at {a:#x} not in the JP palette"
    # 3. all ten bars got ink (words drawn, run repainted)
    assert len(changed) >= 0x400, "expected the whole run repainted"
    # 4. the emitted stage round-trips: gfxpatch reproduces the patched ROM byte-for-byte
    rom2 = bytearray(BASE)
    _, changed2 = gp.repaint(rom2, PAIR)
    tsv = tmp_path / "stage.tsv"
    off = min(changed2)
    data = bytes(changed2[a] for a in range(off, max(changed2) + 1))
    orig = BASE[off:off + len(data)]
    tsv.write_text(f"0x{off:06X}\t{orig.hex()}\t{data.hex()}\n", encoding="ascii")
    out = tmp_path / "patched.gba"
    gfxpatch.patch(ROM, str(tsv), str(out))
    assert out.read_bytes() == bytes(rom), "stage must reproduce gfx_hg05plate's patch exactly"
