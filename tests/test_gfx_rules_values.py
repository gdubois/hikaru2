"""pass 65 pins the rules/support pill-row value words. Same round-trip as the other plate
stages: painting the base ROM straight from gfx_hg05plate's VALUES table must equal what the
shipped stage applies, byte for byte. The second test pins the geometry the pass-60 attempt
got wrong: every value pair streams exactly the pieces the table declares, and every byte the
stage writes sits inside one of those runs (a row pointing at another pair's art is how a
plate stage silently repaints the wrong label).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg05plate as gp   # noqa: E402
import hg05                  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
STAGE = os.path.join(HERE, "..", "patches", "gfx_rules_values.tsv")


def apply_stage():
    rom = bytearray(BASE)
    for line in open(STAGE, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert rom[off:off + len(old)] == old, f"stage drift at {off:#x}"
        rom[off:off + len(new)] = new
    return rom


def test_stage_round_trips_from_values():
    rom = bytearray(BASE)
    for pair in gp.VALUES:
        gp.repaint(rom, pair)
    assert bytes(rom) == bytes(apply_stage())


def test_pieces_declared_match_the_pairs_and_words_fit():
    """Each value pair has the pieces the table names (wide piece first on screen), and the
    English word typesets into the summed canvas at 1x - no silent font downgrade."""
    for pair, (word, idxs) in gp.VALUES.items():
        labels, runs, _, data = hg05.parse(BASE, pair)
        assert max(idxs) < len(runs), f"{pair:#x}: declares {idxs}, pair has {len(runs)}"
        dims = [hg05.item_dims(l, b // 32) for l, (o, b) in zip(labels, runs)]
        for k in idxs[:-1]:
            assert dims[k][0] >= dims[idxs[-1]][0], f"{pair:#x}: wide piece not first"
        canvas_w = sum(dims[k][0] for k in idxs)
        canvas_h = max(dims[k][1] for k in idxs)
        grid = gp.plate_core.typeset_w(word, canvas_w, canvas_h, gp.FONTS)
        assert grid, f"{pair:#x}: {word!r} does not fit {canvas_w}x{canvas_h}"
        assert len(grid[0][0]) <= canvas_w


def test_stage_runs_sit_inside_the_declared_pair_runs():
    owned = set()
    for pair in gp.VALUES:
        labels, runs, _, data = hg05.parse(BASE, pair)
        for off, ln in runs:
            owned.update(range(data + off, data + off + ln))
    for line in open(STAGE, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, _new = line.rstrip("\n").split("\t")
        off, ln = int(off), len(bytes.fromhex(old))
        assert set(range(off, off + ln)) <= owned, f"stage run at {off:#x} leaves the value pairs"
        assert len(old) % 64 == 0, f"stage run at {off:#x} is not whole 4bpp tiles"
