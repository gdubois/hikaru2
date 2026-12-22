"""Pass-230 drawer gate: the pill-unshear cave must not fire on footer draws.

The cave at 0x081BDA04 re-renders the drawer band from the 6 name entries
at 0x0202FFB8 at 6 px pitch whenever the SAD is 0x020329B8. The footer
draws share that SAD but carry 0x93xx glyph-ids, so the cave overwrote the
printer's clean 8 px footer (champion f1457 clean, f1458 sheared).
tools/mk_drawerfix.py re-assembles the cave with a gate after the SAD
check: entry 0's glyph-id >> 8 must be 0x19 (name composer 0x1983+7*k),
else restore. These tests pin the gate's presence, 16-bit-only encoding,
and the TSV diff against the pillunshear-applied cave.
"""
import importlib.util
import os
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
_spec = importlib.util.spec_from_file_location(
    "mk_drawerfix", os.path.join(ROOT, "tools", "mk_drawerfix.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def gated_cave():
    return mod.pill.assemble(mod.pill.CAVE, mod.gated_asm())


def ops():
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    return [(ins.address, ins.mnemonic, ins.op_str)
            for ins in md.disasm(gated_cave(), mod.pill.CAVE)]


def test_gate_checks_entry0_glyph_id_high_byte():
    seq = ops()
    ldrh = [i for i, (_, m, o) in enumerate(seq) if m == "ldrh" and o == "r1, [r1]"]
    assert ldrh, "entry 0 load missing"
    i = ldrh[0]
    assert seq[i + 1][1].startswith("lsr") and seq[i + 1][2] == "r1, r1, #8"
    assert seq[i + 2] == (seq[i + 2][0], "cmp", "r1, #0x19")
    assert seq[i + 3][1] == "bne"  # gate failure -> trampoline -> restore


def test_no_thumb2_wide_forms():
    assert not any(m.endswith(".w") for _, m, _ in ops())


def test_gate_is_smaller_than_padding_budget():
    assert len(gated_cave()) <= mod.pill.PAD_END - mod.pill.CAVE
    assert len(gated_cave()) > len(mod.pill.assemble(mod.pill.CAVE, mod.pill.CAVE_ASM))


def test_tsv_diffs_against_pillunshear_applied_cave():
    rows = [r.split("\t") for r in open(os.path.join(ROOT, "patches", "code_drawerfix.tsv"))
            if r.strip() and not r.startswith("#")]
    assert len(rows) == 1
    off, old, new = int(rows[0][0]), bytes.fromhex(rows[0][1]), bytes.fromhex(rows[0][2])
    assert off == mod.pill.CAVE - mod.pill.BASE
    assert len(old) == len(new) == len(gated_cave())
    assert new == gated_cave()
    # Old bytes are the shipped pill cave followed by zero padding.
    assert old[:len(mod.pill.assemble(mod.pill.CAVE, mod.pill.CAVE_ASM))] == \
        mod.pill.assemble(mod.pill.CAVE, mod.pill.CAVE_ASM)
    assert not any(old[len(mod.pill.assemble(mod.pill.CAVE, mod.pill.CAVE_ASM)):])
