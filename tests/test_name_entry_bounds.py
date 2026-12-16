"""Round-8 bug 1: the name-entry panel must not accept one more glyph than it records.

The mode-2 (alnum) composer writes the pressed glyph at base+6+counter*2 BEFORE it
increments + bound-checks + clamps the counter (the bound is 6, set by
patches/code_namedouble.tsv). With bound 6, press 7 writes at base+6+12 = base+18 -
the NUL slot - while the recorded length stays 6, so typed / pill / registered name
disagree (the user's "the name entry panel allows 1 more char to be entered than the
length actually recorded"). The fix is patches/code_nameguard.tsv (pass 152): the
composer's memcpy call site (0x37004) is re-pointed through a guard cave at 0x16AD40
that reads the PRE-increment counter (scene+0x18) and, when it is already >= 6, takes
the bge over the bl memcpy - press 7 becomes a no-op. The increment+clamp path is
untouched and still clamps to 6.

The guard bound MUST equal code_namedouble's bound - both are the name-entry ceiling.
A silent regression is an entry panel that accepts a 7th glyph into the buffer (the
pill shows it) while the save records only 6.

These tests apply both patches to the base ROM and decode the guard cave and the
namedouble bound site with capstone, so a reverted or drifted bound fails loudly.
Patches: patches/code_nameguard.tsv (pass 152), patches/code_namedouble.tsv (pass 122)."""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, "..", "rom", "Hikaru no Go 2 (Japan).gba")
NAMEGUARD = os.path.join(HERE, "..", "patches", "code_nameguard.tsv")
NAMEDOUBLE = os.path.join(HERE, "..", "patches", "code_namedouble.tsv")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

capstone = pytest.importorskip("capstone", reason="needs capstone to decode the cave")

GUARD_CAVE = 0x16AD40    # guard cave entry (code_nameguard.tsv), 16 bytes
BOUNDS_SITE = 0x37012    # namedouble increment+clamp bound: cmp r0, #N (site A)


def _rows(path):
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        out.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return out


def patched(*stages):
    rom = bytearray(open(ROM, "rb").read())
    for path in stages:
        for off, old, new in _rows(path):
            assert len(old) == len(new), f"row at {off:#x} is not an in-place edit"
            assert rom[off:off + len(old)] == old, f"stage drift at {off:#x}"
            rom[off:off + len(new)] = new
    return rom


def _disasm(rom, addr, nbytes):
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return [(ins.mnemonic, ins.op_str)
            for ins in md.disasm(bytes(rom[addr:addr + nbytes]), addr)]


def _imm(op_str):
    """The last #immediate in a capstone operand string, hex or decimal."""
    hits = re.findall(r"#(0x[0-9a-fA-F]+|\d+)", op_str)
    return int(hits[-1], 0) if hits else None


def test_the_guard_cave_skips_the_copy_once_the_counter_is_at_the_bound():
    rom = patched(NAMEGUARD)
    ins = _disasm(rom, GUARD_CAVE, 16)
    mnem = [m for m, _ in ins]
    # ldrb counter; cmp bound; bge skip; push{lr}; bl memcpy; pop{pc}; skip: bx lr
    assert mnem == ["ldrb", "cmp", "bge", "push", "bl", "pop", "bx"], ins
    assert _imm(ins[1][1]) == 6, f"the guard bound is not 6: {ins[1][1]}"


def test_the_guard_bound_equals_the_recorded_bound():
    rom = patched(NAMEGUARD, NAMEDOUBLE)
    guard = _imm(_disasm(rom, GUARD_CAVE, 16)[1][1])     # cave: cmp r3, #N
    recorded = _imm(_disasm(rom, BOUNDS_SITE, 2)[0][1])  # namedouble: cmp r0, #N
    assert guard == 6, f"guard bound drifted from 6: {guard}"
    assert recorded == 6, f"recorded bound drifted from 6: {recorded}"
    assert guard == recorded, "the guard bound and the recorded bound disagree"