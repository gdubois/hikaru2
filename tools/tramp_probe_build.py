#!/usr/bin/env python3
"""tramp_probe_build.py - run-14 lr-restore control probe builder.

Run-14 watchpoint evidence (wpBAND_base vs wpBAND_min2): the transparent min2
trampoline (bl producer; b.w back) still diverges from base - per press, base
runs the composite stage (stm-fill via A4CC/lr=042C87 + art word via 0x42C0A/
lr=041CF3) while min2 runs the render-side copy (ldm/stm via A490, lr=041DBD/
0420F7). The hook site, cave bytes, table and queue/count paths are proven
identical; the ONE register state that can differ at the dispatch return
(0x43258) is lr:

  base : bl 0x40df0 at 0x43254 sets lr=0x08043259; the producer (push lr ...
         epilogue `pop {r1}; bx r1`) NEVER restores the lr register, so lr at
         the dispatch epilogue is either 0x08043259 (no nested bl on the taken
         path) or a producer-internal leftover (identical in both runs).
  min2 : the trampoline's bl sets lr=0x08FF26D1 instead; same producer; if the
         producer takes the no-nested-bl path, lr at dispatch return DIVERGES.

min3 = a TAIL call (`b producer`, 4 B): the hook's bl already leaves lr =
0x08043259|1 (the base value), the tail call never writes lr, and the
producer's own epilogue returns straight to 0x08043258 - min3 is the only
register-transparent trampoline form (no 16-bit Thumb instruction writes lr;
call-and-restore is impossible in legal Thumb). If min3's band pattern
matches base, the lr mechanism is proven and every trampoline built so far
(full remap `pop {r4-r8, pc}`, min2 tail) carried the same lr clobber. If
min3 still diverges, lr is eliminated and the remaining difference is
timing - the HALT stands.

Layout at the cave (4-aligned, file offset == CPU addr - 0x08000000):
    min2: +0x0 bl 0x08040df0 (T4) ; +0x4 b.w 0x08043258 (T4)   - 8 B, lr clobbered
    min3: +0x0 b 0x08040df0 (T4)                               - 4 B, TAIL call:
          lr untouched (stays the hook's 0x08043259|1), the producer's own
          epilogue returns straight to 0x08043258 - register-transparent.

    python3 -X utf8 tools/tramp_probe_build.py IN.GBA --mode min3 --out OUT.GBA
        [--cave 0xFF26C8] [--verify]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402

BASE = 0x08000000
HOOK_FILE_OFF = 0x43254
HOOK_EXPECT = bytes.fromhex("fdf7ccfd")      # pristine base `bl 0x40df0`
HOOK_MIN = bytes.fromhex("aff338d2")         # `bl cave` (keystone T3), min2/min3
CAVE_DEFAULT = 0xFF26C8
PRODUCER_CPU = 0x08040DF0
RETURN_CPU = 0x08043258                      # instruction after the hook bl
LR_RESTORE = 0x08043259                      # base lr at the dispatch return


def assemble_tail(mode, cave_cpu):
    """Assemble the trampoline tail for `mode`; return (bytes, literal_off|None)."""
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    if mode == "min2":
        src = "bl 0x%08x\nb 0x%08x" % (PRODUCER_CPU, RETURN_CPU)
        enc, _ = ks.asm(src, cave_cpu)
        return bytes(enc), None
    if mode == "min3":
        # FULLY lr-transparent control: the hook's `bl cave` sets lr =
        # 0x%08x|1 - exactly the base lr at the dispatch return. A TAIL call
        # (`b producer`, no link write) leaves lr untouched, and the producer's
        # own epilogue (`pop {r1}; bx r1`, run-14 disasm) returns straight to
        # 0x%08x with the producer's lr state bit-identical to base. No 16-bit
        # Thumb instruction writes lr (T1 push/pop/ldr/mov lists are r0-r7+pc
        # only; wide forms are ARMv6T2), so a call-and-restore trampoline is
        # impossible in legal Thumb - the tail call is the only transparent
        # form. 4 bytes; only the wide branch is T4 (mGBA-legal; real-hardware
        # note in pass-141).
        enc, _ = ks.asm("b 0x%08x" % PRODUCER_CPU, cave_cpu)
        enc = bytes(enc)
        assert len(enc) == 4, "min3 code is %d bytes, expected 4" % len(enc)
        return enc, None
    raise SystemExit("unknown mode %r (min2|min3)" % mode)


def verify(tail, cave_cpu, mode):
    """capstone re-decode: branch targets + the literal word the ldr reads."""
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    insns = list(md.disasm(tail, cave_cpu))
    got = [(i.mnemonic, i.op_str) for i in insns if i.mnemonic not in ("movs",)]
    # capstone prints operand spellings that vary; check the load-bearing facts
    if mode == "min3":
        # tail call: exactly one instruction, b producer, NO link write
        assert len(insns) == 1, "min3 must be a single instruction, got %s" % got
        b0 = insns[0]
        assert b0.mnemonic in ("b", "b.w") and int(b0.op_str, 16) == PRODUCER_CPU, \
            "min3 decodes to %s %s" % (b0.mnemonic, b0.op_str)
        return got
    bl = [i for i in insns if i.mnemonic == "bl"]
    br = [i for i in insns if i.mnemonic.startswith("b")]
    assert len(bl) == 1 and int(bl[0].op_str, 16) == PRODUCER_CPU, \
        "bl decodes to %s %s" % (bl[0].mnemonic, bl[0].op_str)
    assert any(int(b.op_str, 16) == RETURN_CPU for b in br), \
        "no branch back to 0x%08x in %s" % (RETURN_CPU, got)
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--mode", required=True, choices=["min2", "min3"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--cave", default=CAVE_DEFAULT, type=lambda x: int(x, 0))
    ap.add_argument("--verify", action="store_true",
                    help="capstone re-decode the assembled tail")
    ap.add_argument("--rehook", action="store_true",
                    help="re-point the 0x43254 hook bl at --cave (for the "
                         "cave-move discriminator: poison = cave bytes vs "
                         "poison = hook path)")
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    cave_cpu = BASE + a.cave
    tail, lit_off = assemble_tail(a.mode, cave_cpu)
    if a.verify:
        got = verify(tail, cave_cpu, a.mode)
        print("verified %s tail: %s" % (a.mode, got))

    region = bytes(rom[a.cave:a.cave + 16])
    nonzero = sum(1 for b in region if b)
    print("cave 0x%07x: %d nonzero byte(s) in the 16-byte window before write"
          % (a.cave, nonzero))
    # zero the whole 16-byte window first: a shorter tail (min3 = 4 B) over a
    # longer one (min2 = 8 B) must not leave stale dead-code bytes behind
    rom[a.cave:a.cave + 16] = bytes(16)
    rom[a.cave:a.cave + len(tail)] = tail
    if a.rehook:
        ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
        hook, _ = ks.asm("bl 0x%08x" % cave_cpu, BASE + HOOK_FILE_OFF)
        hook = bytes(hook)
        assert len(hook) == 4, "hook bl is %d bytes, expected 4" % len(hook)
        rom[HOOK_FILE_OFF:HOOK_FILE_OFF + 4] = hook
        print("re-hooked 0x%07x -> bl 0x%08x = %s"
              % (HOOK_FILE_OFF, cave_cpu, hook.hex(" ")))
    out = a.out or a.rom
    open(out, "wb").write(bytes(rom))
    print("wrote %s: %s tail (%d bytes) at 0x%07x = %s"
          % (out, a.mode, len(tail), a.cave, tail.hex(" ")))
    return 0


if __name__ == "__main__":
    sys.exit(main())