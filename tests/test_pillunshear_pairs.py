"""Pill-unshear cave: every glyph position must render the same char in
both tile rows.

The pill tilemap (VRAM dump base 0xF000) pairs two tiles per glyph
position: row 3 cols 16-21 = tiles [1, 2, 5, 7, 9, 11], row 4 =
[3, 4, 6, 8, 10, 12]. The pass-217 cave wrote tile k+1 from char k only,
so the bottom row showed the wrong char (tile 3 = char 2 under tile 1 =
char 0) and glyphs 3-5 used the engine's sheared tiles 7-12. The fix in
tools/mk_pillunshear_cave.py writes each char into both pair tiles:
tile = 2k+1+j for k >= 2, k+1+2j for k < 2 (j = 0 top, 1 bottom).

These tests pin the mapping in the assembled cave (disassembly shape) and
in the shipped TSV, so a future edit that drops the pair loop or changes
the formula fails here instead of shipping a two-char-per-glyph pill.
Emulator vision proof (name_entry_type + name_entry_distinct, pair rows
identical) is the rendering gate; this test guards the code that produces
it.
"""
import importlib.util
import os
import struct
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
spec = importlib.util.spec_from_file_location(
    "mk_pillunshear_cave", os.path.join(ROOT, "tools", "mk_pillunshear_cave.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# Tilemap truth (VRAM dump base 0xF000, rows 3/4, cols 16-21).
TOP_ROW = [1, 2, 5, 7, 9, 11]
BOT_ROW = [3, 4, 6, 8, 10, 12]


def pill_tile(k, j):
    """Reference model of the cave's tile formula."""
    return 2 * k + 1 + j if k >= 2 else k + 1 + 2 * j


def disasm(cave_bytes):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    return list(md.disasm(cave_bytes, mod.CAVE))


def test_formula_covers_all_twelve_tiles_exactly_once():
    tiles = [pill_tile(k, j) for k in range(6) for j in (0, 1)]
    assert sorted(tiles) == list(range(1, 13))
    assert [pill_tile(k, 0) for k in range(6)] == TOP_ROW
    assert [pill_tile(k, 1) for k in range(6)] == BOT_ROW


def test_assembled_cave_has_pair_loop_and_formula():
    cave = mod.assemble(mod.CAVE, mod.CAVE_ASM)
    assert len(cave) <= mod.PAD_END - mod.CAVE
    insns = disasm(cave)
    mnems = [(i.mnemonic, i.op_str) for i in insns]
    # k >= 2 arm: tile = 2k+1+j (lsls r1, r5, #1; adds r1, r1, #1)
    assert ("lsls", "r1, r5, #1") in mnems
    assert ("adds", "r1, r1, #1") in mnems
    # r7 (j) is added once in the k >= 2 arm (2k+1+j) and twice in the
    # k < 2 arm (k+1+2j).
    assert mnems.count(("adds", "r1, r1, r7")) == 3
    # j loop bound 2; char loop counts DOWN k=5..0 (spills land after
    # the neighbour's row stores)
    assert ("cmp", "r7, #2") in mnems
    assert ("movs", "r5, #6") in mnems
    assert ("subs", "r5, r5, #1") in mnems
    assert ("cmp", "r5, #0") in mnems
    # dest = B + 32*tile (shift by 5), not the old B + 32 + 32*k
    assert ("lsls", "r1, r1, #5") in mnems
    assert ("adds", "r1, r1, #32") not in mnems
    # Stager-cracked transform (native VRAM captures, 18 glyphs bit-exact):
    # shift s = 3-k, top atlas row r-1, bottom atlas row r+7, a>=12 blank,
    # low nibble first (lsls #28 / lsrs #28 pairs), tone +6.
    assert ("subs", "r0, r0, r5") in mnems
    assert ("subs", "r3, r2, #1") in mnems
    assert ("adds", "r3, r2, #7") in mnems
    assert ("cmp", "r3, #0xc") in mnems
    assert ("lsls", "r2, r2, #0x1c") in mnems
    assert ("lsrs", "r2, r2, #0x1c") in mnems
    assert ("adds", "r2, r2, #6") in mnems
    # Out-of-range pixels spill into neighbour tiles: k=4 -> tile 7+j,
    # k=5 -> tile 9+j, k=0 -> tile 2+2j (lsls r3, r7, #1; adds #2).
    assert ("adds", "r3, r7, #7") in mnems
    # tile 9+j: #9 exceeds the Thumb-1 immediate range, so two steps
    assert mnems.count(("adds", "r3, r3, #2")) >= 2


def test_shipped_tsv_matches_builder():
    tsv = os.path.join(ROOT, "patches", "code_pillunshear.tsv")
    rows = {}
    for line in open(tsv, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        rows[int(off)] = (bytes.fromhex(old), bytes.fromhex(new))
    assert mod.HOOK - mod.BASE in rows
    assert mod.CAVE - mod.BASE in rows
    assert rows[mod.HOOK - mod.BASE][1] == mod.assemble(mod.HOOK, "bl 0x%08X" % mod.CAVE)
    assert rows[mod.CAVE - mod.BASE][1] == mod.assemble(mod.CAVE, mod.CAVE_ASM)
    # old bytes are the base-ROM bytes: hook is the displaced str/movs,
    # cave region is zero padding.
    assert rows[mod.HOOK - mod.BASE][0].hex() == "1060c027"
    assert set(rows[mod.CAVE - mod.BASE][0]) == {0}


def test_w_flag_read_inside_synth6_not_before_bl():
    """W is 6px wide at atlas pitch; the cave narrows it to 4px by skipping
    edge pixels n=0 and n=5 in .synth6. The is-W flag must be read from P
    inside .synth6 (after its push, before b2 clobbers r6) and reloaded
    from the stack each .n_loop iteration, because the parity test
    overwrites r2. Reading it in the caller instead clobbered the row
    counter r2 and the pop restored the flag, not the row: infinite loop,
    white screen on the first pill write."""
    cave = mod.assemble(mod.CAVE, mod.CAVE_ASM)
    insns = disasm(cave)
    mnems = [(i.mnemonic, i.op_str) for i in insns]
    bl_at = [n for n, (m, _) in enumerate(mnems) if m == "bl"]
    assert len(bl_at) == 1
    # No flag extraction in the caller (before the only bl).
    assert ("lsrs", "r2, r6, #0x1c") not in mnems[: bl_at[0]]
    # Inside .synth6: flag from P, saved on the stack, reloaded per n.
    synth_at = mnems.index(("push", "{r0, r1, r2, r4, r5, r6, r7, lr}"))
    assert synth_at > bl_at[0]
    synth = mnems[synth_at:]
    assert ("lsrs", "r2, r6, #0x1c") in synth
    assert ("ldr", "r2, [sp]") in synth
    assert ("push", "{r2}") in synth
    assert ("pop", "{r2}") in synth
    # Edge skip: n==0 (blo) and n==5 (beq) only when flag set.
    assert ("cmp", "r1, #1") in synth and any(m == "blo" for m, _ in synth)
    assert ("cmp", "r1, #5") in synth and any(m == "beq" for m, _ in synth)
