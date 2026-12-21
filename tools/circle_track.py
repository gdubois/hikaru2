#!/usr/bin/env python3
"""circle_track.py - generate patches/code_circletrack.tsv (pass 165).

Round-8 bug 1 (re-opened by pass 164): the name-entry composer's flashing circle
advances +14 px per entered glyph (the cursor-x writer at 0x370FC computes
x = 0x82 + 14n - the `<<1` at 0x37106 is wide-era pitch) while the glyph slots
step +7 px (narrow pitch, pass 155), so from the 2nd character the circle drifts
right of the slot the next glyph appears in. The pass-163 NOP of the `<<1` was
reverted (pass 164): it kills name-entry keyboard input, mechanism unexplained.

Fix shape (pass 164's candidate (a), consumer-side): the circle is drawn by the
consumer at 0xBD14-0xBD26 - it loads the cursor record's x (i16 at rec+0x10,
rec = 0x0201DAB4 for slot 4) and y, parks the pair at [sp,#8]/[sp,#12] and calls
the draw object at 0x8600 with r1 = &struct. The record's x is write-only from
the rest of the game's point of view (read watchpoint: the setter's own compare
and this consumer are the only readers), so the transform can live entirely in
the consumer: hook the `bl 0x8600` at 0xBD26 to a cave that halves the x word
before the call. x' = (x >> 1) + 65 maps 0x82 + 14n -> 0x82 + 7n exactly for
every n (x is always even); y is untouched.

The cave sits in the pass-145-verified zero run at 0x0816AD50..0x0816AE10 (the
nameguard cave ends at 0x0816AD50; 192 B of zeros before the FF pad). It is
inside the 0xBD26 hook's BL range (~61 KB, well within +/-2 MB). The cave uses
T1 push {lr} / pop {pc} (keystone-verified as 0xB500 / 0xBD00, valid Thumb-1
on ARM7TDMI) - no r12 (Thumb-1 cannot mov r12, lr), no stack-offset drift for
the draw call (the struct pointer lives in r1, not sp-relative).

Usage: python3 tools/circle_track.py ROM [--out patches/code_circletrack.tsv]
Verifies: the hook site's old bytes == the base ROM's `bl 0x8600`, the cave
window is zero in the base ROM, capstone decodes the generated cave + hook to
the expected instruction shapes, and the transform identity holds for n 0..6.
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402

BASE = 0x08000000
HOOK = 0x0800BD26          # the consumer's `bl 0x8600` (4 bytes)
DRAW = 0x08008600          # the draw-object call the hook diverts
CAVE = 0x0816AD50          # zero-run tail after the nameguard cave
RUN_END = 0x0816AE10       # first FF pad byte (zeros end at 0x16AE0F)

# T1 push {lr} = 0xB500, T1 pop {pc} = 0xBD00 - proven on ARM7TDMI by queue_hook.py.
# GATE (pass 218): the 0xBD26 hook sits in a generic sprite-update loop, so
# every sprite the engine draws through 0x8600 passes the cave. The transform
# applies ONLY when [r1] is one of the circle's x values, 0x82 + 14n (n=0..6,
# the counter clamp from pass 121); any other x falls through to the draw
# untouched. Without the gate the title card (and every other sprite screen)
# renders shifted - proven by bisect (code_circletrack alone: 19052 diff px
# vs JP at the title route; text-only and gfx-only builds are 0-diff).
CAVE_CODE = """\
push {{lr}}
ldr r0, [r1]
subs r0, r0, #0x82
cmp r0, #84
bhi draw
movs r2, #14
gate_loop:
cmp r0, r2
blo gate_rem
subs r0, r0, r2
bne gate_loop
b transform
gate_rem:
cmp r0, #0
bne draw
transform:
ldr r0, [r1]
lsrs r0, r0, #1
adds r0, #65
str r0, [r1]
draw:
ldr r0, [r5, #8]
bl {DRAW:#x}
pop {{pc}}
"""

_FORBIDDEN = {0xF84D, 0xF85D, 0xE92D, 0xE8BD, 0xE9BD, 0xB081}


def verify_no_t2(b, label):
    """Reject any halfword that ARM7TDMI would execute as garbage."""
    for i in range(0, len(b) - 1, 2):
        h = b[i] | b[i + 1] << 8
        assert h not in _FORBIDDEN, f"{label}: forbidden halfword {h:#06x} at +{i}"


def verify_capstone(b, addr, expected_mnemonics, label):
    """Capstone round-trip: decode and check mnemonic sequence."""
    try:
        import capstone
    except ImportError:
        print(f"  (capstone not available, skipping decode check for {label})")
        return
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    got = []
    for insn in md.disasm(b, addr):
        got.append(insn.mnemonic)
    assert got == expected_mnemonics, \
        f"{label}: expected {expected_mnemonics}, got {got}"


def verify_math():
    """x' = (x >> 1) + 65 maps 130 + 14n -> 130 + 7n for n in 0..6."""
    for n in range(7):
        x = 130 + 14 * n
        xp = (x >> 1) + 65
        expected = 130 + 7 * n
        assert xp == expected, f"n={n}: (x>>1)+65 = {xp}, expected {expected}"


def build(rom):
    """Generate cave + hook bytes; return (cave_bytes, hook_bytes, rows)."""
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)

    # --- Cave ---
    src = CAVE_CODE.format(DRAW=DRAW)
    enc, _ = ks.asm(src, addr=CAVE)
    cave = bytes(enc)
    verify_no_t2(cave, "cave")
    verify_capstone(cave, CAVE, [
        "push", "ldr", "subs", "cmp", "bhi", "movs", "cmp", "blo", "subs",
        "bne", "b", "cmp", "bne", "ldr", "lsrs", "adds", "str", "ldr", "bl",
        "pop",
    ], "cave")

    # --- Hook (bl HOOK -> CAVE, 4 bytes) ---
    hook_src = f"bl {CAVE:#x}"
    enc2, _ = ks.asm(hook_src, addr=HOOK)
    hook = bytes(enc2)
    verify_no_t2(hook, "hook")
    verify_capstone(hook, HOOK, ["bl"], "hook")

    # --- ROM verification ---
    hook_off = HOOK - BASE
    cave_off = CAVE - BASE
    run_end_off = RUN_END - BASE

    old_hook = rom[hook_off:hook_off + 4]
    assert old_hook == bytes.fromhex("fcf76bfc"), \
        f"hook site drift: expected fcf76bfc, got {old_hook.hex()}"

    window = rom[cave_off:run_end_off]
    assert all(b == 0 for b in window), \
        f"cave window 0x{CAVE:X}..0x{RUN_END:X} not all zeros"

    assert len(cave) <= len(window), \
        f"cave ({len(cave)} B) exceeds window ({len(window)} B)"

    # --- TSV rows ---
    rows = []
    # Hook site
    rows.append((hook_off, old_hook, hook))
    # Cave (pad window with zeros to avoid size change? No - TSV rows can be
    # different lengths as long as old matches. But build.py asserts
    # len(new) == len(old). So cave row: old = cave-length zeros, new = cave.
    cave_old = b"\x00" * len(cave)
    rows.append((cave_off, cave_old, cave))

    return cave, hook, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("rom", help="base ROM path")
    ap.add_argument("--out", default="patches/code_circletrack.tsv")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    verify_math()
    cave, hook, rows = build(rom)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("# code_circletrack.tsv - pass 165: cursor-x pitch fix (14px -> 7px)\n")
        f.write("# hook 0x0800BD26: bl 0x8600 -> bl cave; cave transforms x then calls draw\n")
        for off, old, new in rows:
            f.write(f"{off}\t{old.hex()}\t{new.hex()}\n")

    print(f"wrote {a.out} ({len(rows)} rows)")
    print(f"  hook  0x{HOOK - BASE:X}: {bytes.fromhex('fcf76bfc').hex()} -> {hook.hex()}")
    print(f"  cave  0x{CAVE - BASE:X}: {len(cave)} bytes {cave.hex()}")


if __name__ == "__main__":
    main()