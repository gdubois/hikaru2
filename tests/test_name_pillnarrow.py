"""Pass 174: the name pill renders typed ASCII as narrow 6x12 body glyphs.

The narrow queue path at 0x405C2 trampolines (4-byte thumb bl) to a cave at
0x81BD850 that self-stages the carrier slice: it bit-spreads the 2bpp 6x12 art
into the drawer band at 0x020329B8 + slot*64 as 16 rows x 4 B (two halfword
stores per source row, 6 px low-nibble-left, px6-7 padded 0) - the layout the
drawer's DMA3 consumes at the 6 px pitch - instead of the 3 B/row staging that
striped the cell. These tests pin the patch rows and the cave's contract on the
base ROM so a rebuild without the patch (or a drifted generator) fails here.
"""
import os
import struct

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROM = os.path.join(REPO, "rom", "Hikaru no Go 2 (Japan).gba")
TSV = os.path.join(REPO, "patches", "code_pillnarrow.tsv")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

capstone = pytest.importorskip("capstone", reason="needs capstone to decode the cave")

HOOK_OFF = 0x405C2          # narrow-path prologue (file offset)
CAVE_OFF = 0x1BD850         # cave file offset
CAVE = 0x081BD850           # cave vram address
LOOP = 0x081BD87C           # row-loop head inside the cave
JOIN = 0x080405EA           # consumer continuation the cave branches back to
BAND = 0x020329B8           # drawer band base the cave stages into
RESOLVER = 0x0800A094       # carrier-slice resolver (param 3 chain)
RUN = 122                   # cave run length in the TSV row
WIDE_HOOK_OFF = 0x405A2     # wide-branch prologue (file offset, pass 178)
CAVE2_OFF = 0x1BDA04        # pass-178 cave2 file offset
CAVE2 = 0x081BDA04          # cave2 vram address
RUN2 = 342                  # cave2 run length in the TSV row
MAP_OFF = CAVE2 + 154       # code->ASCII table after the payload


def _rows():
    out = []
    for ln in open(TSV):
        if ln.startswith("#") or not ln.strip():
            continue
        off, old, new = ln.rstrip("\n").split("\t")
        out.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return out


def _patched():
    rom = bytearray(open(ROM, "rb").read())
    for off, old, new in _rows():
        assert len(old) == len(new), f"row at {off:#x}: hex lengths differ"
        assert rom[off:off + len(old)] == old, f"row at {off:#x}: old bytes drifted"
        rom[off:off + len(old)] = new
    return rom


def _disasm(rom, off, vaddr, nbytes):
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return [(ins.address, ins.mnemonic, ins.op_str)
            for ins in md.disasm(bytes(rom[off:off + nbytes]), vaddr)]


def _has(ins, mnemonic, operand=None):
    return any(mn == mnemonic and (operand is None or op == operand)
               for _, mn, op in ins)


def test_the_tsv_is_exactly_the_hook_and_the_cave_run():
    rows = _rows()
    assert [off for off, _, _ in rows] == [HOOK_OFF, CAVE_OFF, WIDE_HOOK_OFF, CAVE2_OFF]
    _, hook_old, hook_new = rows[0]
    assert len(hook_old) == len(hook_new) == 4
    _, cave_old, cave_new = rows[1]
    assert len(cave_old) == len(cave_new) == RUN
    assert cave_old == b"\x00" * RUN, "the cave run must start as zeroed ROM"
    _, wide_old, wide_new = rows[2]
    assert wide_old == bytes.fromhex("0c20b080"), "wide prologue drifted"
    assert len(wide_new) == 4
    _, cave2_old, cave2_new = rows[3]
    assert len(cave2_old) == len(cave2_new) == RUN2
    assert cave2_old == b"\x00" * RUN2, "the cave2 run must start as zeroed ROM"


def test_the_wide_path_trampoline_reaches_cave2():
    rom = _patched()
    ins = _disasm(rom, WIDE_HOOK_OFF, WIDE_HOOK_OFF | 0x08000000, 4)
    assert ins[0][1] == "bl", ins
    assert int(ins[0][2], 16) == CAVE2, ins


def test_the_cave2_map_carries_the_demo_and_alnum_fullwidth_codes():
    rom = _patched()
    table = bytes(rom[CAVE2_OFF + MAP_OFF - CAVE2:CAVE2_OFF + RUN2])
    pairs = [(table[i] | table[i + 1] << 8, table[i + 2])
             for i in range(0, len(table) - 2, 3)]
    pairs = [(c, ch) for c, ch in pairs if c]
    # the idle demo (8x) and alnum-typed W are code 0x8276; fullwidth Latin must map
    assert (0x8276, ord("W")) in pairs, pairs
    assert (0x8260, ord("A")) in pairs and (0x8279, ord("Z")) in pairs
    assert (0, 0) not in pairs


def test_the_cave2_restages_narrow_on_a_hit_and_replays_wide_on_a_miss():
    rom = _patched()
    ins = _disasm(rom, CAVE2_OFF, CAVE2, RUN2)
    assert _has(ins, "push", "{r4, r7, lr}")
    # hit: narrow record header, resolver param 5, band + slot*64, 3 B/row spread
    assert _has(ins, "movs", "r0, #6") and _has(ins, "strh", "r0, [r6, #4]")
    assert _has(ins, "movs", "r0, #5") and _has(ins, "bl", f"{RESOLVER:#x}")
    assert _has(ins, "movw", "r1, #0x29b8") and _has(ins, "movt", "r1, #0x203")
    assert _has(ins, "ldrb", "r2, [r7, #8]")
    assert _has(ins, "strh", "r4, [r1, #2]") and _has(ins, "strh", "r4, [r1]")
    assert _has(ins, "adds", "r0, #3") and _has(ins, "movs", "r3, #0x24")
    # hit tail mirrors the pass-174 cave: record mirror, [sp,#0x3d8], then JOIN with
    # the same two saved halfwords (r7, lr) left on the stack as the proven cave
    assert _has(ins, "strh", "r0, [r6, #0x12]")
    assert _has(ins, "str", "r0, [sp, #0x3d8]")
    assert _has(ins, "pop", "{r4}")
    assert any(mn == "b.w" and int(op, 16) == JOIN for _, mn, op in ins)
    # miss: replay the wide prologue and return into the wide continuation
    idx = next(i for i, (_, mn, _) in enumerate(ins) if mn == "pop" and "{r4, r7, pc}" in _)
    assert _has(ins[idx - 2:idx], "movs", "r0, #0xc")
    assert _has(ins[idx - 2:idx], "strh", "r0, [r6, #4]")


def test_the_narrow_path_trampoline_reaches_the_cave():
    rom = _patched()
    assert struct.unpack_from("<I", rom, HOOK_OFF)[0] == 0xF945F17D
    ins = _disasm(rom, HOOK_OFF, HOOK_OFF | 0x08000000, 4)
    assert ins[0][1] == "bl", ins
    assert int(ins[0][2], 16) == CAVE, ins


def test_the_cave_stages_six_px_rows_the_dma_consumes():
    rom = _patched()
    ins = _disasm(rom, CAVE_OFF, CAVE, RUN)
    # narrow record header: w=6, h=12, then the resolver call with param 5
    assert _has(ins, "movs", "r0, #6") and _has(ins, "strh", "r0, [r6, #4]")
    assert _has(ins, "movs", "r0, #0xc") and _has(ins, "strh", "r0, [r6, #6]")
    assert _has(ins, "movs", "r0, #5") and _has(ins, "bl", f"{RESOLVER:#x}")
    # band base 0x020329B8 + slot*64
    assert _has(ins, "movw", "r1, #0x29b8") and _has(ins, "movt", "r1, #0x203")
    assert _has(ins, "ldrb", "r2, [r7, #8]")
    # one 4 B row per 3 B source row: two halfword stores then +4 stride
    assert _has(ins, "strh", "r4, [r1, #2]") and _has(ins, "strh", "r4, [r1]")
    assert _has(ins, "adds", "r1, #4") and _has(ins, "adds", "r0, #3")
    # 12 source rows: cmp against slice+36 with a back-edge to the loop head
    assert _has(ins, "movs", "r3, #0x24")
    assert _has(ins, "blo", f"{LOOP:#x}")
    # record mirror + return into the consumer continuation
    assert _has(ins, "strh", "r0, [r6, #0x12]")
    assert ins[-1][1] in ("b", "b.w") and int(ins[-1][2], 16) == JOIN
