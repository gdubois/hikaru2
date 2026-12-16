#!/usr/bin/env python3
"""queue_hook.py - run 18: the queue-level code16 remap at the printer dispatcher.

Form chosen on run-18 evidence (pass-145): the composer object's queue table
(0x0202FFB8 = printer instance 0x0202F030 + 0xF88, the "idx cache" fn1/writer read) is
written per press by the producer 0x08040DF0 and read by the pill renderer; the measure
window (0x08040D00) consumes the same records for cursor pitch. The producer is reached
only through the printer dispatcher 0x08043234 (object kind 1 -> `bl 0x08040DF0` at
0x08043254; no BL caller of the producer exists ROM-wide, so the dispatcher bl is the
single hook carrier). The producer tail and the composer caller region are densely packed
or cursed (run 14-18: the composer bl sites are read as data by an unknown reader), so the
hook is a bl-target swap at 0x08043254 into a free-space cave that:
  1. tail-calls the producer unchanged (r0 = r2, the object record) and carries its
     return flag in r9 across the walk - the walk's loop registers must not clobber
     r0, the dispatcher caller reads it (run-18 bisect: v4/v5 hangs),
  2. walks the 6 name slots (rec0 = queue+0, stride 4; the slot count lives in the
     scene record, not the queue - fixed 6 slots = max name length),
  3. for each record whose code16 hits the remap table, rewrites code16 to the ASCII
     code: the render pass is code-driven with no surface term (pass-137 pin 5 /
     remap_table.py ruling), so a code16 <= 0xFF takes the NARROW body-font path while
     the input buffer and the save file keep the full-width codes (zero save-side change;
     old WIDE saves render narrow through the same chain).
Kana codes get no table entry and stay wide (user ruling).

Table placement: the 111-code derivation of remap_table.py, recomputed here from the
pinned pool addresses (remap_table.POOLS/decode) - stride-4 pairs (wide16, ascii16),
terminated by sentinel 0xFFFF. Noop build = sentinel only: the walk runs, matches
nothing, pixel-identical to base (run 15/17 gate lesson).

    python3 -X utf8 tools/queue_hook.py build [--noop] [--out PATH]
"""
import argparse
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402

from remap_table import POOLS, POOL_ENTRIES, decode  # noqa: E402

BASE = 0x08000000
SITE = 0x08043254          # dispatcher 0x43234: bl 0x08040DF0 (producer)
# run-18 bisect: zero-run bytes are NOT free space (cave at 0x08098F4C hung at >=12B
# writes - referenced data; its 0x104B run carries 16 literal refs). The code cave must
# sit within +/-2MB of SITE (Thumb BL range): the 395B all-zero run at 0x0816AC85 has 0
# literal refs and FF-padding before it - but it STARTS ODD, and an odd-aligned cave
# straddles a halfword: the CPU fetches the halfword at 0x0816AC84, whose low byte is
# the FF pad, executing garbage (bxlr build froze to the title screen). Even-aligned
# start 0x0816AC86 (392B zero) is proven live: bx-lr-only build = flow intact, pill
# band-only diff vs base (producer skipped). The 842B run at 0x081BDA04 looked bigger
# but is pointer-referenced (0x087D7CC8/CCC) - dead like 0x08098F4C. The start must
# ALSO be 4-aligned: the ldr-literal pool sits at CAVE+align(len,4) and ldr imm is a
# word index - at 0x...86 the pool landed 2-mod-4, the imms truncated, and every pool
# ldr pointed mid-code (real-table build rendered pixel-identical to base: the walk
# read a garbage queue pointer). 0x0816AC88 = first 4-aligned offset in the run.
CAVE = 0x0816AC88
# The table does NOT need proximity: the cave loads it via an ldr-literal (any range).
# 0x08E2246C = freespace.py 7776B region, proven inert (run-18 regiononly build:
# pixel-identical to base AND queue-identical, 0 literal refs).
TABLE = 0x08E2246C
# ARM7TDMI = Thumb-1 only: T2 push/pop and movw/movt (0xE8xx/0xF2xx/0xF4xx) execute as
# garbage (run-18 bisect v5 hang). Cave code must stay T1; 32-bit addresses go through
# an ldr-literal pool appended after the code. Thumb BL range is +/-2MB, NOT +/-32MB:
# keystone's bl to the old 14.5MB-away cave emitted hw2 bits[15:14]=11 (0xD10A/0x0AD1),
# an undefined-instruction form the GBA CPU traps on - every patched run froze at the
# first SITE exec (f715) with the cave never entered (run-18 bisect v6: trampmag magic
# never landed, queue frozen at the 2 f715 memcpy hits). Keep CAVE inside +/-2MB of
# SITE; short-range bl encodings are keystone-correct (fd f7 cc fd byte-for-byte).
QUEUE = 0x0202FFB8         # producer queue table = printer 0x0202F030 + 0xF88
PRODUCER = 0x08040DF1
# 2 scratch words in the verified-free input-buffer window (base+0x38..0x44, 13B):
SCRATCH = 0x0202A9E0


def pairs(rom):
    """(wide16, ascii16) per remap_table.py ruling: SJIS -> NFKC -> single 0x20..0x7E."""
    out = []
    seen = set()
    for _kind, _name, va in POOLS:
        for i in range(POOL_ENTRIES):
            code = int.from_bytes(rom[va - BASE + i * 2:va - BASE + i * 2 + 2], "big")
            s = decode(code)
            if not s:
                continue
            n = unicodedata.normalize("NFKC", s)
            if len(n) == 1 and 0x20 <= ord(n) <= 0x7E and code not in seen:
                seen.add(code)
                out.append((code, ord(n)))
    return out


# NOTE: the producer's frame runs [sp-4..sp-56] below the dispatcher's sp (push
# {r4-r7,lr} + push {r5,r6,r7} + sub sp,#0x14), so [sp,#-N] scratch slots below sp are
# INSIDE the callee frame (run-18 bisect: every stack-scratch cave killed the fill).
# The walk is register-only; r4-r7 are saved/restored by a T1 push {r4-r7,lr} /
# pop {r4-r7,pc} pair (T1 legal; keystone emits T2 ldr-literal 0x4Cxx for high-Rt
# [pc] loads - never let those into the cave: bounce via r0 + mov instead).
# regs: r0 qcode/narrow + pool bounce, r2 queue ptr, r3 pair ptr, r4 SCRATCH shadow
# then the match-branch record index, r5 queue slot offset (0..20 step 4: the 6
# code16 slots of the 4-byte queue records - code u16 then an x,y byte pair;
# stepping 2 walked the xy halfwords as codes and stopped at rec2, leaving rec3-5
# wide and the producer's trailing-space pushes unremapped: pass-150 root cause of
# the 3-glyph pill and the wide name), r6 = rec0's producer x (the left-anchored
# base, pass-127), r7 = the queue x-byte span. The producer return rides in the
# verified-free scratch word at SCRATCH. The cave is
# assembled by keystone (Thumb mode) and then GUARDED: verify_cave()
# capstone-disassembles it and rejects any v6T2/v7 form
# (push.w 0xE92D, T3 str/ldr sp 0xF84D/0xF85D, movw/movt, ldrd/strd, .w branches)
# that the ARM7TDMI executes as garbage - the run-18 bisect hangs were exactly this.
#
# bug-2 pitch fix: the producer lays the 6 records at the wide 14 px pitch
# (x = base + i*14, the caret constant), so the remapped narrow glyphs land a full
# pitch apart - the name renders double-width (the user's "double the width of the
# rest of the text"). The per-surface pitch writer stays unpinned (pass 128/129),
# so the cave overrides the record x directly instead: each remapped record gets
# x = base + i*7 (the body narrow pitch), left-anchored at rec0's producer x
# (pass-127: the run is left-anchored, no recentering). Table-gated - only records
# the code walk remaps are re-laid, so body/keyboard text (a different queue) is
# untouched. r4 is free once the strh consumes the ascii code; r1 is walk-free.
CAVE_CODE = """
push {{r4-r7, lr}}
ldr r0, [pc, #0]
mov r4, r0
mov r0, r2
bl {PROD}
str r0, [r4]
ldr r2, [pc, #0]
ldrb r6, [r2, #2]
adds r7, r2, #2
movs r5, #0
loop:
ldr r3, [pc, #0]
ploop:
ldrh r4, [r3]
ldrh r0, [r2, r5]
cmp r4, #0
beq pnext
cmp r4, r0
bne pskip
ldrh r4, [r3, #2]
strh r4, [r2, r5]
lsrs r4, r5, #2
lsls r1, r4, #3
subs r1, r1, r4
adds r1, r1, r6
strb r1, [r7, r5]
b pnext
pskip:
adds r3, #4
b ploop
pnext:
adds r5, #4
cmp r5, #24
blo loop
ldr r0, [pc, #0]
mov r4, r0
ldr r0, [r4]
pop {{r4-r7, pc}}
"""
# ldr-pc literal slots in stream order; _POOL_WORDS matches 1:1
_POOL_WORDS = [SCRATCH, QUEUE, TABLE, SCRATCH]
_FORBIDDEN = {0xF84D, 0xF85D, 0xE92D, 0xE8BD, 0xE9BD, 0xB081}


def verify_cave(b):
    """Capstone-guard: no v6T2/v7 halfwords anywhere in the assembled cave."""
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    bad = []
    i = 0
    while i < len(b):
        h = b[i] | b[i + 1] << 8
        if h in _FORBIDDEN:
            bad.append((i, hex(h)))
        i += 2
    n = 0
    for ins in md.disasm(b, CAVE):
        if ins.mnemonic in ("movw", "movt", "ldrd", "strd", "push", "pop") and ins.size == 4:
            bad.append((ins.address - CAVE, ins.mnemonic))
        if ins.mnemonic.startswith("b.") or ins.mnemonic in ("blx",):
            bad.append((ins.address - CAVE, ins.mnemonic))
        n += 1
        i_end = ins.address - CAVE + ins.size
        if i_end > len(b):
            break
    assert not bad, bad
    return n


def cave_build(ks):
    """Assemble the Thumb-1 cave with keystone; ldr-pool imms patched in stream order."""
    src = CAVE_CODE.format(PROD=hex(PRODUCER))
    enc, _ = ks.asm(src, addr=CAVE)
    out = bytearray()
    pc_ldr = []
    i = 0
    n = len(enc)
    while i < n:
        h = enc[i] | enc[i + 1] << 8
        assert h not in (0xF84D, 0xF85D), i  # v7 T3 str/ldr sp = garbage on ARM7TDMI
        if h & 0xF800 == 0x4800 and (h >> 11) & 1:  # ldr rt, [pc, #imm]
            pc_ldr.append(len(out))
        out += h.to_bytes(2, "little")
        i += 2
    pool = CAVE + ((len(out) + 3) & ~3)
    assert pool % 4 == 0, hex(pool)  # ldr-literal pool must be word-aligned
    assert len(pc_ldr) == len(_POOL_WORDS), pc_ldr
    for k, (i, w) in enumerate(zip(pc_ldr, _POOL_WORDS)):
        rt = out[i + 1] & 7  # 0x4800 | rt<<8 -> high byte bits 0-2
        target = pool + 4 * k  # each ldr site loads ITS OWN pool word
        pc_base = (CAVE + i + 4) & ~3  # ldr-literal PC is Align(addr+4, 4)
        imm = (target - pc_base) // 4
        assert pc_base + 4 * imm == target, (i, imm)  # no truncation allowed
        assert 0 <= imm <= 255, (i, imm)
        h = 0x4800 | rt << 8 | imm
        out[i], out[i + 1] = h & 0xFF, h >> 8
    out += b"\x00" * (pool - CAVE - len(out))
    for w in _POOL_WORDS:
        out += (w & 0xFFFFFFFF).to_bytes(4, "little")
    verify_cave(bytes(out))
    return bytes(out)


def build(rom, table):
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    n = bytearray(rom)
    enc, _ = ks.asm("bl %s" % hex(CAVE | 1), addr=SITE)
    old = bytes(rom[SITE - BASE:SITE - BASE + 4])
    # site shape pinned by dis_dispatch.txt (r18): 0x43254 = bl 0x08040DF0
    n[SITE - BASE:SITE - BASE + 4] = bytes(enc)
    cbytes = cave_build(ks)
    assert len(cbytes) <= 128, len(cbytes)
    n[CAVE - BASE:CAVE - BASE + len(cbytes)] = cbytes
    t = bytearray()
    for w, a in table:
        t += (w & 0xFFFF).to_bytes(2, "little") + (a & 0xFFFF).to_bytes(2, "little")
    t += b"\x00\x00\x00\x00"  # sentinel: pair code 0 (pool codes are never 0)
    assert len(t) <= 682, len(t)
    n[TABLE - BASE:TABLE - BASE + len(t)] = t
    # (off, old, new) rows for patches/code_queuehook.tsv (build.py GFX_STAGES):
    # site = the BL swap; cave + table land in proven-zero runs, so old = same-length
    # zeros, asserted here so a region that stopped being zero fails at generation.
    rows = [
        (SITE - BASE, old, bytes(enc)),
        (CAVE - BASE, bytes(rom[CAVE - BASE:CAVE - BASE + len(cbytes)]), cbytes),
        (TABLE - BASE, bytes(rom[TABLE - BASE:TABLE - BASE + len(t)]), bytes(t)),
    ]
    for off, o, nw in rows:
        if off != SITE - BASE:
            assert o == b"\0" * len(o), f"run at {off:#x} is no longer zero"
    return bytes(n), old, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "pairs", "tsv"])
    ap.add_argument("--noop", action="store_true")
    ap.add_argument("--out", default="work/nameremap/r18/scratch_r18_queue.gba")
    ap.add_argument("rom", nargs="?", default="rom/Hikaru no Go 2 (Japan).gba")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    tab = [] if a.noop else pairs(rom)
    if a.cmd == "pairs":
        for w, x in tab:
            print("%04X -> %02X" % (w, x))
        return
    out, old, rows = build(rom, tab)
    if a.cmd == "tsv":
        # build.py apply_tsv parses the off field with int() = DECIMAL (all other
        # patches/*.tsv stages are decimal too); hex here once drifted the site to 0xa8f6.
        for off, o, nw in rows:
            print("%d\t%s\t%s" % (off, o.hex(), nw.hex()))
        return
    Path(a.out).write_bytes(out)
    print("site %08x: %s -> bl %08x | %d pairs -> %s"
          % (SITE, old.hex(), CAVE | 1, len(tab), a.out))


if __name__ == "__main__":
    main()
