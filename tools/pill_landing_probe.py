#!/usr/bin/env python3
"""Pass 202 landing probe: in-place narrow-leg geometry rewrite, verified encodings.

Prior probes (toned/coadjust/sl5) rendered an EMPTY band because their halfword
encodings were invalid/wrong for ARMv4T (0x2100 movs, 0x4682 mov r2,r0 clobbering
the pack, fabricated str encodings). This probe uses only encodings verified
against the observed byte stream (MOV T2 = 0x4600|(Rm<<3)|Rd; LDRB imm Rt field
bits 2-0; MOV T1 = 0x2000|(imm<<3)|Rd) and capstone-verifies every halfword
before mgba runs.

Fix shape (all inside the 0x08042C06 stager, narrow leg only; no bl, lr kept,
additive old+w store + native store pair untouched; wide leg untouched):
  0x42B42  119d -> 0520  movs r5,#0   (r8 = s44*4 becomes 0; r5 reloaded 0x42B60)
  0x42B98  clean pack: ldrb r2,[r3,#2]; ldrb r0,[r3,#3]; lsls #8; orrs;
          ldrb r1,[r3,#4]; lsls #16; orrs  -> r2 = px0-px5 at n0-n5 (window+2
          cancels the row_start-2 term); 7 nops fill 0x42B98-0x42BB2
  0x42BB4  1199 -> 0120  movs r1,#0   (maskA gate: cmp 0,0 -> ble skips maskA)
  0x42BD4  119c -> 0420  movs r4,#0   (tone loop k=0..sl, addend base sp+4+4k,
          identical column alignment to the shipped path since r8=4*s44 cancels)
sl (r10) stays 7 -> maskB skipped (cmp #6 bgt); s44 stack slot keeps its value
for any reader outside this function.
"""
import os, shutil, struct, subprocess, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPPED = os.path.join(ROOT, "work", "p198", "shipped.gba")
SCRATCH = os.path.join(ROOT, "work", "p198", "scratch_land.gba")
SHOTDIR = os.path.join(ROOT, "work", "p198", "shots_land")
WSL_REPO = "/mnt/d/ai_workbench/translate/hikaru2"

# expected current (defect) halfwords at each site
SITE_A = (0x42B42, "119d", "0025")            # movs r5,#0 (capstone-verified enc)
SITE_B_OFF = 0x42B98
SITE_B_CUR = ("1a78", "5878", "0002", "0243", "9978", "d878", "0002",
              "0143", "0904", "0a43", "1209", "1879", "0007", "1218")
SITE_B_NEW = ("9a78", "d878", "0002", "0243", "1979", "0904", "0a43",
              "00bf", "00bf", "00bf", "00bf", "00bf", "00bf", "00bf")
SITE_C = (0x42BB4, "1199", "0021")            # movs r1,#0 (capstone-verified enc)
SITE_D = (0x42BD4, "119c", "0024")            # movs r4,#0 (capstone-verified enc)

EXPECT_MN = [
    "ldrb r2, [r3, #2]", "ldrb r0, [r3, #3]", "lsls r0, r0, #8", "orrs r2, r0",
    "ldrb r1, [r3, #4]", "lsls r1, r1, #0x10", "orrs r2, r1",
]

W_ART = bytes.fromhex(
    "230023" "230023" "230023"
    "232323" "232323" "232323"
    "303202" "303202" "002300" "002300" "000000" "000000")
TONE = 6


def nibbles(w):
    return [(w >> (4 * i)) & 0xF for i in range(8)]


def px(art3):
    return [art3[0] & 0xF, art3[0] >> 4, art3[1] & 0xF,
            art3[1] >> 4, art3[2] & 0xF, art3[2] >> 4]


def landed_word(row):
    """Clean pack at n0-n5 + tone +6 on nonzero (k=0..7), n6-n7 zero."""
    p = px(W_ART[row * 3:row * 3 + 3])
    w = 0
    for k in range(6):
        v = (p[k] + TONE) if p[k] else 0
        w |= v << (4 * k)
    return w


def verify(encodings, expect):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for hw, want in zip(encodings, expect):
        got = [i.mnemonic + " " + i.op_str for i in md.disasm(bytes.fromhex(hw), 0)]
        got = got[0] if got else "?"
        assert got == want, "encoding %s decodes to %r, want %r" % (hw, got, want)


def main():
    verify(["0025"], ["movs r5, #0"])
    verify(["0021"], ["movs r1, #0"])
    verify(["0024"], ["movs r4, #0"])
    verify(list(SITE_B_NEW[:7]), EXPECT_MN)

    d = bytearray(open(SHIPPED, "rb").read())
    off_a, cur_a, new_a = SITE_A
    assert d[off_a:off_a + 2].hex() == cur_a, "site A bytes %s" % d[off_a:off_a + 2].hex()
    d[off_a:off_a + 2] = bytes.fromhex(new_a)
    assert d[SITE_B_OFF:SITE_B_OFF + 28].hex() == "".join(SITE_B_CUR)
    d[SITE_B_OFF:SITE_B_OFF + 28] = bytes.fromhex("".join(SITE_B_NEW))
    off_c, cur_c, new_c = SITE_C
    assert d[off_c:off_c + 2].hex() == cur_c
    d[off_c:off_c + 2] = bytes.fromhex(new_c)
    assert d[SITE_D[0]:SITE_D[0] + 2].hex() == SITE_D[1]
    d[SITE_D[0]:SITE_D[0] + 2] = bytes.fromhex(SITE_D[2])
    open(SCRATCH, "wb").write(d)
    print("landed scratch written; patched sites:")
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for ins in md.disasm(bytes(d[SITE_B_OFF:SITE_B_OFF + 14]), SITE_B_OFF):
        print("  %08X  %s %s" % (ins.address, ins.mnemonic, ins.op_str))

    os.makedirs(SHOTDIR, exist_ok=True)
    outbin = "work/p198/wram_land1700.bin"
    cmd = ["wsl.exe", "-e", "bash", "-lc",
           "cd %s && python3 -X utf8 tools/mgba_run.py work/p198/scratch_land.gba "
           "--frames 1710 --route tools/routes/name_entry_type.txt "
           "--shot 1220,1300,1500,1700 --shot-out work/p198/shots_land "
           "--ramdump 1700:wram=%s" % (WSL_REPO, outbin)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=400)
    if p.returncode != 0:
        print("MGBA RC=%d" % p.returncode)
        print("STDOUT:", p.stdout[-2000:])
        print("STDERR:", p.stderr[-2000:])
        sys.exit(1)
    print(p.stdout[-1200:])

    wram = open(os.path.join(ROOT, outbin), "rb").read()
    base = 0x20329B8 - 0x2000000
    ok = True
    for slot in range(4):
        b = wram[base + slot * 64: base + slot * 64 + 64]
        words = [struct.unpack_from("<I", b, r * 4)[0] for r in range(16)]
        nz = [(r, w) for r, w in enumerate(words) if w]
        print("slot %d nonzero: %s" % (slot, [(r, "%08X" % w) for r, w in nz]))
        if slot == 0:
            exp = {9 + r: landed_word(r) for r in range(7)}
            got = dict(nz)
            if got != exp:
                ok = False
                print("  MISMATCH slot0: want", {r: "%08X" % w for r, w in exp.items()})
    print("BAND_OK" if ok else "BAND_BAD")
    return 0 if ok else 2


if __name__ == "__main__":
    main()