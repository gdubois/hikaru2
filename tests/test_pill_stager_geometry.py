"""Pass 198: pin the pill-stager band geometry that renders the typed name as
vertical bars, and the clean fix target the drawer consumes.

The pill drawer (DMA3 copy 0x72E4-0x7346) consumes the name band at
0x020329B8 + slot*64 verbatim: each staged row's 6 pixels are read from
nibbles n0-n5 (low nibble left, 2bpp). The stager composite store pair at
pc 0x08042C06 stages the 6x12 narrow carrier (3 B/row) into that band.

For the EN name the stager's narrow branch (taken when [sp+0x60]==0, branch
at 0x08042B70) mis-reads the row:
  * the window lands 2 bytes early (window = row_start - 2, via the rnd term
    and the -4 at 0x08042B6A), so the row's 3 bytes sit at b2,b3,b4 of the
    5-byte read instead of b0,b1,b2;
  * the pack (le32>>4) | (b4<<28) at 0x08042BAC / 0x08042BB0 then lands
    px0-px4 at nibbles n3-n7 and drops px5;
  * maskA[3]=0xFFFFF000 (0x08042BB4-0x08042BC2, s44=3) clears n0-n2 and the
    tone loop (0x08042BD4-0x08042BFE) adds +6 to the nonzero nibbles 3-7.
The drawer reads n0-n5, so it sees ink at columns 3-7 = the vertical bars.

Ground truth: work/p198/en_shipped_glyphsrc.log HIT 1-7 (the shipped bar
words) and the shipped W art (patches/gfx_nameatlas_w.tsv NEW image at ROM
offset 8442296 = 0x0880D1B8 = rec+8 = 0x0880C57C + 36*0x57, the narrow
carrier W cell). The stager is unpatched engine code, so the capstone pins
below read the JP ROM directly.
"""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROM = os.path.join(REPO, "rom", "Hikaru no Go 2 (Japan).gba")

# Shipped W art: 6x12 2bpp low-nibble-left, 3 B/row, 12 rows. Byte-identical
# to the shipped build (gfx_nameatlas_w.tsv NEW image; rec+8 W cell).
W_ART = bytes.fromhex(
    "230023" "230023" "230023"   # rows 0-2
    "232323" "232323" "232323"   # rows 3-5
    "303202" "303202"            # rows 6-7
    "002300" "002300"            # rows 8-9
    "000000" "000000"            # rows 10-11
)
# The two atlas bytes preceding the W cell (0x0880D1B6/D1B7), read by the
# misaligned window for row 0 (glyphsrc dump line 40: 00 00).
W_PRE = bytes([0x00, 0x00])

# Probe-verified shipped band words for W rows 0-6 (glyphsrc HIT 1-7): the
# vertical bars. Ink sits at nibbles n3-n7; px5 is dropped.
SHIPPED_BARS = [
    0x90089000, 0x90089000, 0x90089000,
    0x98989000, 0x98989000, 0x98989000,
    0x89890000,
]

MASKA3 = 0xFFFFF000   # maskA[3] (table 0x08689D68) clears n0-n2
TONE = 6              # tone loop adds +6 to nonzero nibbles 3..7


def _nibbles(word):
    return [(word >> (4 * k)) & 0xF for k in range(8)]


def _px(art3):
    """The 6 pixels of a 3-byte 2bpp low-nibble-left art row."""
    return [art3[0] & 0xF, art3[0] >> 4, art3[1] & 0xF,
            art3[1] >> 4, art3[2] & 0xF, art3[2] >> 4]


def shipped_band_word(row):
    """Reproduce the shipped stager narrow-path band word for W row `row`.

    Decodes 0x08042B4E-0x08042C06 exactly: misaligned window (row_start-2),
    5-byte read, pack (le32>>4)|(b4<<28), maskA[3], tone +6 on n3-n7.
    """
    ext = W_PRE + W_ART
    window = row * 3                       # = (2 + row*3) - 2 in ext coords
    b = [ext[window + i] for i in range(5)]
    le32 = b[0] | b[1] << 8 | b[2] << 16 | b[3] << 24
    pack = (le32 >> 4) | (b[4] << 28)
    pack &= MASKA3                         # maskA[3]
    for k in range(3, 8):                  # tone loop k = s44..sl = 3..7
        if (pack >> (4 * k)) & 0xF:
            pack += TONE << (4 * k)
    return pack & 0xFFFFFFFF


def clean_band_word(row):
    """The fix target: window = row_start, 3-byte read, le32 direct.

    px0-px5 land at nibbles n0-n5 (low nibble left); n6-n7 stay zero. This is
    the layout the drawer's n0-n5 read consumes as a clean 6 px glyph.
    """
    ext = W_PRE + W_ART
    row_start = 2 + row * 3
    b = [ext[row_start + i] for i in range(3)]
    return (b[0] | b[1] << 8 | b[2] << 16) & 0x00FFFFFF


def test_the_decoded_chain_reproduces_the_probe_bars():
    got = [shipped_band_word(r) for r in range(7)]
    assert got == SHIPPED_BARS, (
        "decoded narrow-path chain diverges from probe HIT 1-7: %s"
        % ["%08X" % g for g in got])


def test_the_bars_put_ink_at_columns_3_to_7_and_drop_px5():
    for row in range(7):
        n = _nibbles(shipped_band_word(row))
        art = W_ART[row * 3:row * 3 + 3]
        px = _px(art)
        # maskA[3] clears n0-n2 (the shifted-out window bytes).
        assert n[0] == 0 and n[1] == 0 and n[2] == 0, (
            "row %d: maskA[3] should clear n0-n2, got %s" % (row, n))
        # px0-px4 are shifted to n3-n7, tone +6 on each nonzero pixel.
        for j in range(5):
            expect = (px[j] + TONE) if px[j] else 0
            assert n[3 + j] == expect, (
                "row %d: px%d should land at n%d as %d, got %d"
                % (row, j, 3 + j, expect, n[3 + j]))
        # px5 (the 6th pixel) is dropped by the <<28 pack overflow; the
        # drawer's n0-n5 read never sees it.


def test_the_clean_fix_target_places_px0_px5_at_columns_0_to_5():
    for row in range(7):
        n = _nibbles(clean_band_word(row))
        px = _px(W_ART[row * 3:row * 3 + 3])
        assert n[:6] == px, (
            "row %d: clean layout should stage px0-px5 at n0-n5 %s, got %s"
            % (row, px, n[:6]))
        assert n[6] == 0 and n[7] == 0, (
            "row %d: n6-n7 must stay zero for a 6 px glyph, got %s"
            % (row, n))


# ---- pin the defect geometry against the shipped (unpatched) engine code ----

@pytest.mark.skipif(not os.path.exists(ROM), reason="needs the shipped game-2 ROM")
def test_the_shipped_narrow_path_encodes_the_misaligned_pack():
    capstone = pytest.importorskip("capstone", reason="needs capstone")
    rom = open(ROM, "rb").read()
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)

    def at(addr, n=2):
        o = addr - 0x08000000
        return list(md.disasm(bytes(rom[o:o + n]), addr))

    def imm(ins):
        hits = re.findall(r"#(0x[0-9a-fA-F]+|\d+)", ins.op_str)
        return int(hits[-1], 0) if hits else None

    # window -4 at 0x08042B6A; narrow-branch beq at 0x08042B70.
    assert at(0x08042B6A)[0].mnemonic == "subs"
    assert imm(at(0x08042B6A)[0]) == 4
    assert at(0x08042B70)[0].mnemonic == "beq"
    # pack >>4 at 0x08042BAC and <<28 at 0x08042BB0: hardcoded immediates a
    # geometry/mask constant patch cannot change (the fix is an instruction
    # rewrite of this narrow branch).
    assert at(0x08042BAC)[0].mnemonic == "lsrs"
    assert imm(at(0x08042BAC)[0]) == 4
    assert at(0x08042BB0)[0].mnemonic == "lsls"
    assert imm(at(0x08042BB0)[0]) == 28
    # additive store old+w at 0x08042C02 = gate-1's rule, present in code.
    assert at(0x08042C02)[0].mnemonic == "adds"


# ---- pass 200: pin gate-1's additive rule against the clean 6 px target ----

# W rows 0-6 under gate-1: new = old + w with old=0 (gate_old=False), w =
# clean 3-byte pack at window=row_start plus the +6 tone addend on nonzero
# nibbles k=0..7; the drawer reads n0-n5 at 6 px so n6-n7 stay zero.
GATE1_CLEAN_WORDS = [0x890089] * 3 + [0x898989] * 3 + [0x89890] * 1


def gate1_clean_word(row):
    art3 = W_ART[3 * row:3 * row + 3]
    w = 0
    for k, v in enumerate(_px(art3)):
        if v:
            v += TONE
        w |= v << (4 * k)
    return w & 0xFFFFFFFF


def test_gate1_additive_rule_reproduces_the_clean_six_px_words():
    got = [gate1_clean_word(r) for r in range(7)]
    assert got == GATE1_CLEAN_WORDS, ["%08X" % g for g in got]
    for row in range(7):
        w = gate1_clean_word(row)
        n = _nibbles(w)
        assert n[6] == 0 and n[7] == 0, row
        # the additive rule must diverge from the shipped bars on every row
        # (ink at n0-n5 vs n3-n7): that divergence is the defect.
        assert shipped_band_word(row) != w, row


# ---- pass 206: pin the art-side inverse-encoding falsification ----

def test_pass206_art_side_inverse_is_unsolvable_under_the_straddle_coupling():
    """The measured window law (slope 3, 5-byte read) makes the shipped nibble
    map unsolvable for any inverse-encoded art region: the straddled byte at
    window+3 is b3 of row r (high nibble pinned 0 by clean n6=0) and b0 of row
    r+1 (high nibble pinned px0(r+1)+6), disjoint whenever px0 has ink.
    tools/pill_inverse_proof.py is the analysis; this pins the algebra."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "pill_inverse_proof", os.path.join(REPO, "tools", "pill_inverse_proof.py"))
    pip = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pip)
    px_rows = [[a & 0xF, a >> 4, b & 0xF, b >> 4, c & 0xF, c >> 4]
               for a, b, c in zip(W_ART[0::3], W_ART[1::3], W_ART[2::3])]
    # a single row IS solvable (the map inverts nibble-wise; the two pinned
    # zero nibbles are the only self-constraints and they hold)...
    t0 = pip.clean_nibbles(px_rows[0])
    req = pip.required_high_low(t0)
    assert req[(3, 1)] == 0 and req[(4, 0)] == 0
    assert req[(0, 1)] == t0[0] << 4 and req[(1, 0)] == t0[1]
    assert req[(1, 1)] == t0[2] << 4 and req[(3, 0)] == t0[5] - 6
    # ...but no two consecutive inked rows are: the straddle is disjoint.
    for r in (0, 1, 2, 3, 4, 5):
        assert pip.straddle_conflict(pip.clean_nibbles(px_rows[r]),
                                     pip.clean_nibbles(px_rows[r + 1])) is not None, r


# ---- pass 200 continuation: pin the attributed caller + store contract ----

@pytest.mark.skipif(not os.path.exists(ROM), reason="needs the shipped game-2 ROM")
def test_the_attributed_caller_and_store_contract_bytes():
    """The writer/caller geometry the pass-200 probe line rests on.

    Caller function 0x42944 stages one cell per iteration of the loop at
    0x42A18-0x42A6E: gate `bne` on a done-mark, `bl` into the stager stub
    0x42CB4 (lr=0x42A45 at every store hit), `strh` done-mark back. The
    stager's composite store is additive (old base [sp+0x5c]) inside a row
    loop bounded by [sp+0x4c], entered past the leg gate `beq` at 0x42B70.
    """
    capstone = pytest.importorskip("capstone", reason="needs capstone")
    rom = open(ROM, "rb").read()
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)

    def at(addr, n=2):
        o = addr - 0x08000000
        return list(md.disasm(bytes(rom[o:o + n]), addr))[0]

    # caller cell loop: done-gate, stub call, done-mark write.
    assert at(0x08042A38).mnemonic == "bne"
    assert at(0x08042A40, 4).mnemonic == "bl"
    assert at(0x08042A48).mnemonic == "strh"
    # leg gate between the wide verbatim leg and the narrow pack leg.
    assert at(0x08042B70).mnemonic == "beq"
    # additive old base + composite store + row-loop bound.
    assert at(0x08042C00).mnemonic == "ldr"
    assert "#0x5c" in at(0x08042C00).op_str
    assert at(0x08042C06).mnemonic == "str"
    assert at(0x08042C0A).mnemonic == "ldr"
    assert "#0x4c" in at(0x08042C0A).op_str
    assert at(0x08042C0C).mnemonic == "cmp"
    assert at(0x08042C0E).mnemonic == "ble"