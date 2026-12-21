"""Round-8 bug 1: the name-entry cursor circle must advance at the narrow glyph pitch.

The cursor-x writer at 0x370FC computes x = 0x82 + 14n (wide-era pitch) while the
glyph slots step +7 px (narrow pitch, pass 155). Pass 163's NOP of the `<<1` at
0x37106 killed keyboard input (pass 164 bisect). Pass 165 fixes it consumer-side:
the draw call at 0xBD26 is hooked to a cave that halves x before the call, so
x' = (x >> 1) + 65 = 0x82 + 7n. This test pins the patch shape and the transform
identity so the fix cannot regress silently.
"""
import os
import re
import struct
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROM = os.path.join(REPO, "rom", "Hikaru no Go 2 (Japan).gba")
BUILD = os.path.join(REPO, "build.py")
TSV = os.path.join(REPO, "patches", "code_circletrack.tsv")
GENERATOR = os.path.join(REPO, "tools", "circle_track.py")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

capstone = pytest.importorskip("capstone", reason="needs capstone to decode the cave")

HOOK = 0xBD26            # the consumer's bl 0x8600 (file offset)
CAVE = 0x16AD50          # zero-run tail (file offset)
CAVE_RAM = 0x0816AD50    # RAM address
DRAW_RAM = 0x08008600    # draw function RAM address

OLD_HOOK = bytes.fromhex("fcf76bfc")  # bl 0x8600 in the base ROM
CAVE_BYTES = bytes.fromhex(
    "00b50868823854280bd80e22904202d3801afbd101e0002803d10868400841300860"
    "a8689df644fc00bd")


def _stage_list():
    src = open(BUILD, encoding="utf-8").read()
    return re.findall(r'"(patches/[^"]+\.tsv)"', src)


def _rows(path):
    out = []
    for row in open(path, encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old, new = row.rstrip("\n").split("\t")
        out.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return out


def _staged():
    rom = bytearray(open(ROM, "rb").read())
    for st in _stage_list():
        for off, old, new in _rows(os.path.join(REPO, st)):
            assert rom[off:off + len(old)] == old, f"drift at {off:#x} ({st})"
            rom[off:off + len(new)] = new
    return rom


def _disasm(rom, addr, nbytes):
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return [(ins.mnemonic, ins.op_str)
            for ins in md.disasm(bytes(rom[addr:addr + nbytes]), addr)]


class TestCircleTrackPatch:
    """The code_circletrack.tsv stage is correctly shaped and staged."""

    def test_stage_is_in_the_build_list(self):
        assert "patches/code_circletrack.tsv" in _stage_list()

    def test_tsv_exists_and_has_two_rows(self):
        assert os.path.exists(TSV)
        rows = _rows(TSV)
        assert len(rows) == 2, f"expected 2 rows (hook + cave), got {len(rows)}"

    def test_hook_row_replaces_bl_with_cave_branch(self):
        rows = _rows(TSV)
        hook_row = [(off, old, new) for off, old, new in rows if off == HOOK]
        assert len(hook_row) == 1
        off, old, new = hook_row[0]
        assert old == OLD_HOOK, f"hook old bytes drift: {old.hex()}"
        assert len(new) == 4, "hook must be a 4-byte BL"

    def test_cave_row_writes_the_expected_bytes(self):
        rows = _rows(TSV)
        cave_row = [(off, old, new) for off, old, new in rows if off == CAVE]
        assert len(cave_row) == 1
        off, old, new = cave_row[0]
        assert old == b"\x00" * len(CAVE_BYTES), "cave old bytes must be zeros"
        assert new == CAVE_BYTES, f"cave bytes mismatch: {new.hex()}"

    def test_staged_rom_has_hook_at_site(self):
        rom = _staged()
        hook_bytes = bytes(rom[HOOK:HOOK + 4])
        assert hook_bytes != OLD_HOOK, "hook site still has the original bl"
        # Decode the new bl and verify it targets the cave
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
        for insn in md.disasm(hook_bytes, HOOK + 0x08000000):
            assert insn.mnemonic == "bl"
            target = int(insn.op_str.replace("#", ""), 16)
            assert target == CAVE_RAM, f"bl targets {target:#x}, expected cave {CAVE_RAM:#x}"

    def test_staged_rom_cave_decodes_to_expected_shape(self):
        rom = _staged()
        insns = _disasm(rom, CAVE, len(CAVE_BYTES))
        mnemonics = [m for m, _ in insns]
        assert mnemonics == [
            "push", "ldr", "subs", "cmp", "bhi", "movs", "cmp", "blo", "subs",
            "bne", "b", "cmp", "bne", "ldr", "lsrs", "adds", "str", "ldr",
            "bl", "pop",
        ]

    def test_cave_halves_x_and_adds_65(self):
        rom = _staged()
        insns = _disasm(rom, CAVE, len(CAVE_BYTES))
        # lsrs r0, r0, #1  (the halving shift)
        lsrs = [op for m, op in insns if m == "lsrs"]
        assert len(lsrs) == 1
        assert "#1" in lsrs[0], f"shift is not >>1: {lsrs[0]}"
        # adds r0, #65  (the pitch correction)
        adds = [op for m, op in insns if m == "adds"]
        assert len(adds) == 1
        assert "#65" in adds[0] or "#0x41" in adds[0], f"addend is not 65: {adds[0]}"

    def test_cave_calls_draw_function(self):
        rom = _staged()
        # Read from file offset, disassemble at RAM address so BL targets resolve
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
        cave_bytes = bytes(rom[CAVE:CAVE + len(CAVE_BYTES)])
        insns = [(ins.mnemonic, ins.op_str)
                 for ins in md.disasm(cave_bytes, CAVE + 0x08000000)]
        bls = [op for m, op in insns if m == "bl"]
        assert len(bls) == 1
        target = int(bls[0].replace("#", ""), 16)
        assert target == DRAW_RAM, f"bl targets {target:#x}, expected draw {DRAW_RAM:#x}"

    def test_gate_accepts_only_circle_xs(self):
        """The 0xBD26 hook sits in a generic sprite loop: the cave must
        transform only x = 0x82 + 14n (n=0..6) and pass every other sprite
        through untouched (the ungated cave shifted the whole title card)."""
        rom = _staged()
        insns = _disasm(rom, CAVE, len(CAVE_BYTES))
        ops = [op for _, op in insns]
        assert any("#0x82" in op or "#130" in op for op in ops), "gate base 0x82 missing"
        assert any("#84" in op or "#0x54" in op for op in ops), "gate range 14*6 missing"
        assert any("#14" in op or "#0xe" in op for op in ops), "gate step 14 missing"

        def gate(x):
            r = x - 0x82
            if r > 84:
                return False
            while True:
                if r < 14:
                    return r == 0
                r -= 14
                if r == 0:
                    return True

        for n in range(7):
            assert gate(0x82 + 14 * n), f"circle x n={n} rejected"
        for x in (0, 4, 20, 65, 100, 131, 143, 145, 229, 240, -8):
            assert not gate(x), f"non-circle x {x} accepted"

    def test_transform_identity_holds(self):
        """x' = (x >> 1) + 65 maps 130 + 14n -> 130 + 7n for n in 0..6."""
        for n in range(7):
            x = 130 + 14 * n
            xp = (x >> 1) + 65
            expected = 130 + 7 * n
            assert xp == expected, f"n={n}: transform gives {xp}, expected {expected}"

    def test_generator_produces_matching_tsv(self):
        """tools/circle_track.py regenerates the shipped TSV byte-for-byte."""
        result = subprocess.run(
            [sys.executable, GENERATOR, ROM, "--out", "/dev/stdout"],
            capture_output=True, text=True, cwd=REPO
        )
        # The generator writes to --out; with /dev/stdout it prints.
        # Instead, run it to a temp file and compare.
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".tsv", delete=False) as f:
            tmp = f.name
        try:
            subprocess.run(
                [sys.executable, GENERATOR, ROM, "--out", tmp],
                check=True, cwd=REPO
            )
            gen_content = open(tmp, encoding="utf-8").read()
            shipped_content = open(TSV, encoding="utf-8").read()
            # Compare only the data rows (skip comment headers)
            gen_rows = [l for l in gen_content.splitlines()
                        if l.strip() and not l.startswith("#")]
            shipped_rows = [l for l in shipped_content.splitlines()
                            if l.strip() and not l.startswith("#")]
            assert gen_rows == shipped_rows, "generator output drifted from shipped TSV"
        finally:
            os.unlink(tmp)

    def test_no_t2_instructions_in_cave(self):
        """ARM7TDMI executes T2 halfwords as garbage; reject them."""
        rom = _staged()
        cave_bytes = bytes(rom[CAVE:CAVE + len(CAVE_BYTES)])
        forbidden = {0xF84D, 0xF85D, 0xE92D, 0xE8BD, 0xE9BD, 0xB081}
        for i in range(0, len(cave_bytes) - 1, 2):
            h = cave_bytes[i] | cave_bytes[i + 1] << 8
            assert h not in forbidden, f"forbidden T2 halfword {h:#06x} at +{i}"