"""Composite-writer chain simulator over a glyphsrc probe log.

Converged 36/36 on the JP band census (work/p192/jp2_glyphsrc.log): the
pass-193 "residual families" were slot-regex artifacts (the SL regex was too
strict, so s44 always read 0), and the pass-194 "27 stores" was a census
undercount (the reg regex dropped 9 of 36; glyphsrc now masks gprs to u32).

Run against a probe log (tools/glyphsrc.py --src --r3dump):
    python tools/sim_chain.py <log>            # hypothesis matrix
    python tools/sim_chain.py <log> --census   # + first-fire/re-fire split

Replays the 0x08042B6C-0x08042C0A synthesis chain per stager store
(pc=08042C0A):

    pack  = s60 ? u32le(b[0:4]) : (u32le(b[0:4]) >> 4) | b[4] << 28
    w     = pack & maskA[s44] & maskB[sl]          # s44 = [sp+0x44], sl = r10
    tone  = native loop 0x08042BEA-0x08042BFE: w += v << 4k for each masked
            ink nibble k (gate tbl[k] & w, addend v << 4k, same index k)
    new   = old + w

`b` is the source window (6 B) the probe reconstructed as src = P + delta with
P = u32[rec+8] (the r3 register at the store PC is a scratch value, NOT the
read pointer - measured; see pass 192).

--census splits the 36 stores into the initial pass (24 stores, offsets
4..28/36..80/96..112, all from a zero dst) and the re-staging pass (12
stores, offsets 36-60 + 96-112, which rewrite the initial pass's output). The
re-fire rule is pinned: a re-fire reads old = the initial pass's new value
(additive chain), is NOT gated on old being non-zero (offsets 36/40 re-stage
from old=0), and is NOT always identical (offsets 52/56 add top-nibble ink).
"""
import re
import sys
from collections import OrderedDict

HIT = re.compile(r"HIT (\d+)\s+f=\d+\s+pc=([0-9A-F]+) lr=[0-9A-F]+ addr=([0-9A-F]+) "
                 r"old=([0-9A-F]+) new=([0-9A-F]+)")
REG = re.compile(r"r0=(-?[0-9A-F]{8}) r1=(-?[0-9A-F]{8}) r2=(-?[0-9A-F]{8}) r3=(-?[0-9A-F]{8}) "
                 r"r4=(-?[0-9A-F]{8}) r5=(-?[0-9A-F]{8}) r6=(-?[0-9A-F]{8}) r7=(-?[0-9A-F]{8}) "
                 r"r8=(-?[0-9A-F]{8}) r9=(-?[0-9A-F]{8}) sl=(-?[0-9A-F]{8}) fp=(-?[0-9A-F]{8}) "
                 r"ip=(-?[0-9A-F]{8}) sp=(-?[0-9A-F]{8})")
SL = re.compile(r"\s+\[sp\+([0-9A-F]{2})\] = ([0-9A-F]{8}|\?+)")
HEX = re.compile(r"^\s+([0-9A-F]{8})\s+((?:[0-9A-F]{2}\s*)+)$")
SRC = re.compile(r"SRC rec=([0-9A-F]{8}) P=([0-9A-F]{8})")
SRCL = re.compile(r"^\s+src=([0-9A-F]{8}) r6=(\d+)")

MASK_A = [0xFFFFFFFF, 0xFFFFFFF0, 0xFFFFFF00, 0xFFFFF000,
          0xFFFF0000, 0xFFF00000, 0xFF000000, 0xF0000000]
MASK_B = [0x0000000F, 0x000000FF, 0x00000FFF, 0x0000FFFF,
          0x000FFFFF, 0x00FFFFFF, 0x0FFFFFFF, 0xFFFFFFFF]


def parse(path):
    hits, cur = [], None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = HIT.match(line)
        if m:
            cur = {"pc": m.group(2), "addr": int(m.group(3), 16),
                   "old": int(m.group(4), 16), "new": int(m.group(5), 16),
                   "regs": None, "slots": {}, "P": None, "src": None, "sb": None}
            hits.append(cur)
            continue
        if cur is None:
            continue
        m = REG.search(line)
        if m:
            # libmgba hands back signed c_int gprs; the probe printed them with
            # %08X, so high-bit-set regs land in the log with a leading '-'.
            cur["regs"] = [int(g, 16) & 0xFFFFFFFF for g in m.groups()]
            continue
        m = SL.match(line)
        if m:
            cur["slots"][int(m.group(1), 16)] = (
                None if m.group(2).startswith("?") else int(m.group(2), 16))
            continue
        m = SRC.search(line)
        if m:
            cur["P"] = int(m.group(2), 16)
            continue
        m = SRCL.match(line)
        if m:
            cur["src"] = int(m.group(1), 16)
            continue
        m = HEX.match(line)
        if m:
            a, b = int(m.group(1), 16), [int(x, 16) for x in m.group(2).split()]
            if cur["src"] is not None and cur["sb"] is None and a == cur["src"]:
                cur["sb"] = b
    return hits


def simulate(h, mb_index=lambda s: s, gate_old=False):
    r, s = h["regs"], h["slots"]
    s60 = s.get(0x60) or 0
    s44 = s.get(0x44) or 0
    sl = r[10]
    b = h["sb"][:6]
    pack = (b[0] | b[1] << 8 | b[2] << 16 | b[3] << 24) & 0xFFFFFFFF
    if not s60:
        pack = (pack >> 4) | (b[4] << 28)
    w = pack & MASK_A[min(s44, 7)] & MASK_B[min(mb_index(sl), 7)]
    v = 6  # JP rec[0x12] == 0 on every hit of the converged run
    # Native tone loop (0x08042BEA-0x08042BFE): k = s44..sl; gate = tbl[k] & w
    # with tbl[k] = 15 << 4k (nibble k of the running w); addend local[k] =
    # v << 4k (local filled 0x080429E8-0x080429F4 as local[j] = v << 4j).
    # Gate index and addend index are the SAME k - pass 192's sim shifted the
    # addend to s44+i, which only agrees when s44 == 0.
    for i in range(8):
        if ((w >> (4 * i)) & 0xF) != 0:
            if gate_old and (((h["old"]) >> (4 * i)) & 0xF) != 0:
                continue
            idx = i
            if 0 <= idx <= 7:
                w = (w + (v << (4 * idx))) & 0xFFFFFFFF
    return (h["old"] + w) & 0xFFFFFFFF


BAND = 0x020329D8


def census(hits):
    """Split the composite census into the initial pass and the re-staging
    pass and pin the first-fire/re-fire rule (pass 195 gate 1).

    hits: composite stores (pc=08042C0A) in log order. The initial pass
    writes each band word once from a zero dst; the re-staging pass then
    rewrites a fixed subset (offsets 36-60 + 96-112) reading the initial
    pass's output as `old` (additive chain). A re-fire is therefore NOT gated
    on the native old dst being non-zero (offsets 36/40 re-stage from old=0)
    and is NOT always an identical rewrite (offsets 52/56 add top-nibble
    ink). Returns True when every re-fire obeys old == initial new.
    """
    byaddr = OrderedDict()
    for h in hits:
        byaddr.setdefault(h["addr"], []).append(h)
    initial = sorted((a - BAND, hs[0]) for a, hs in byaddr.items())
    restaged = sorted((a - BAND, hs) for a, hs in byaddr.items() if len(hs) > 1)
    print("census: %d composite stores = %d initial-pass + %d re-staging"
          % (len(hits), len(byaddr), len(restaged)))
    print("  initial-pass offsets (%2d): %s"
          % (len(initial), " ".join(str(o) for o, _ in initial)))
    print("  re-staging offsets  (%2d): %s"
          % (len(restaged), " ".join(str(o) for o, _ in restaged)))
    rule = sum(1 for _, hs in restaged
               if all(h["old"] == hs[0]["new"] for h in hs[1:]))
    ident = add = 0
    for _, hs in restaged:
        for h in hs[1:]:
            if h["new"] == hs[0]["new"]:
                ident += 1
            else:
                add += 1
    print("  re-fire rule (re-fire old == initial new): %d/%d words"
          % (rule, len(restaged)))
    print("  re-fire outcome: %d identical (w=0), %d additive (w!=0)"
          % (ident, add))
    return rule == len(restaged)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else "jp2_glyphsrc.log"
    comp = [h for h in parse(path) if h["pc"] == "08042C0A"]
    if "--census" in sys.argv:
        census(comp)
    hits = [h for h in comp if h["regs"] and h["sb"]]
    for name, mb, gate in [("mb=sl", lambda s: s, False),
                           ("mb=sl-1", lambda s: s - 1, False),
                           ("mb=sl gate_old", lambda s: s, True),
                           ("mb=sl-1 gate_old", lambda s: s - 1, True)]:
        ok, bad = 0, []
        for h in hits:
            if simulate(h, mb, gate) == h["new"]:
                ok += 1
            else:
                bad.append(h["addr"] - 0x20329D8)
        print("%-18s ok %2d/%d bad %s" % (name, ok, len(hits), bad))


if __name__ == "__main__":
    main()