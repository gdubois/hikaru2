"""Pass 206: the pill art-side inverse-encoding falsification proof.

Step 1 (measured, work/p205/win_table.log): the composite-store window law
on shipped EN is deterministic and periodic - within every glyph pass the
window offset into the art region is src - P = 3*r6 + c, slope exactly 3
(5-byte read at stride 3 => consecutive windows straddle by 2 bytes), c
constant per pass and stable across frames for the same pass.

Step 2 (this file): under that law the shipped nibble map

    le32 = b0 | b1<<8 | b2<<16 | b3<<24
    pack = (le32 >> 4) | (b4 << 28)
    pack &= 0xFFFFF000            # maskA[3] clears n0-n2
    tone: n3..n7 nonzero -> +6   # tone loop 0x08042BD4-0x08042BFE

cannot land the gate-1 clean word on two consecutive rows for ANY choice of
region bytes. The straddled byte at window+3 is b3 of row r (high nibble
pinned to 0 because the clean target pins n6 = 0) and b0 of row r+1 (high
nibble pinned to px0(r+1)+6, >= 6 whenever px0 has ink); the byte at
window+4 is b4 of row r (low nibble pinned to 0 because the clean target
pins n7 = 0) and b1 of row r+1 (low nibble pinned to px1(r+1)+6). Both
requirements are disjoint for any glyph row pair with ink at px0 or px1,
so no inverse-encoded art region exists. Exact algebraic falsification,
not a search failure.

Run: python3 -X utf8 tools/pill_inverse_proof.py [win_table.log]
"""
import re
import sys

TONE = 6


def clean_nibbles(px):
    """gate-1 clean target nibbles t0..t7 for one art row's 6 pixels."""
    return [(v + TONE if v else 0) for v in px] + [0, 0]


def required_high_low(t):
    """The nibble values the shipped map forces at each window byte.

    pack nibbles: p0 = b0>>4, p1 = b1&0xF, p2 = b1>>4, p3 = b2&0xF,
    p4 = b2>>4, p5 = b3&0xF, p6 = b3>>4, p7 = b4&0xF. Landed n0-n2 are the
    untoned p0-p2; landed n3-n7 are p+6 when nonzero. Inverting:
    pre_k = t_k for k<3, pre_k = t_k-6 (0 when t_k==0) for k>=3.
    Returns dict (byte index, half) -> pinned nibble value.
    """
    def pre(k):
        return t[k] if k < 3 else (t[k] - TONE if t[k] else 0)
    return {
        (0, 1): pre(0) << 4,   # b0 high  = p0
        (1, 0): pre(1),        # b1 low   = p1
        (1, 1): pre(2) << 4,   # b1 high  = p2
        (2, 0): pre(3),        # b2 low   = p3
        (2, 1): pre(4) << 4,   # b2 high  = p4
        (3, 0): pre(5),        # b3 low   = p5
        (3, 1): pre(6) << 4,   # b3 high  = p6, pinned 0 (clean n6 = 0)
        (4, 0): pre(7),        # b4 low   = p7, pinned 0 (clean n7 = 0)
    }


def straddle_conflict(t_prev, t_next):
    """Disjointness of consecutive rows at the two straddled bytes."""
    p = required_high_low(t_prev)
    n = required_high_low(t_next)
    # window+3: prev b3 high nibble (pinned 0) vs next b0 high nibble (pre0).
    if n[(0, 1)] != 0:
        return (3, p[(3, 1)], n[(0, 1)])
    # window+4: prev b4 low nibble (pinned 0) vs next b1 low nibble (pre1).
    if n[(1, 0)] != 0:
        return (4, p[(4, 0)], n[(1, 0)])
    return None


def main():
    log = sys.argv[1] if len(sys.argv) > 1 else "work/p205/win_table.log"
    txt = open(log).read()
    rows = []
    for blk in txt.split("HIT ")[1:]:
        m = re.search(r"pc=08042C0A lr=\S+ addr=([0-9A-F]+) old=\S+ new=([0-9A-F]+)", blk)
        r6 = re.search(r"r6=([0-9A-F]+)", blk)
        r4 = re.search(r"r4=([0-9A-F]+)", blk)
        rec = re.search(r"rec=\S+ P=u32\[rec\+8\]=([0-9A-F]+)", blk)
        src = re.search(r"src=([0-9A-F]+)", blk)
        f = re.search(r"f=(\d+)", blk)
        if not (m and r6 and r4 and rec and src):
            continue
        word = (int(m.group(1), 16) - 0x020329B8) // 4
        off = int(src.group(1), 16) - int(rec.group(1), 16)
        rows.append((int(f.group(1)), word, int(r6.group(1), 16),
                     int(r4.group(1), 16), off))
    bad = 0
    prev = None
    for row in rows:
        f, word, r6, r4, off = row
        if prev and prev[0] == f and prev[3] == r4 and r6 == prev[2] + 1:
            if off - prev[4] != 3:
                bad += 1
        prev = row
    print("store hits parsed: %d, slope-3 violations: %d" % (len(rows), bad))
    seen = {}
    for f, word, r6, r4, off in rows:
        seen.setdefault((f, r4, word // 8), off - 3 * r6)
    for k in sorted(seen):
        print("pass f=%d r4=%d words %d-: c=%+d" % (k[0], k[1], k[2] * 8, seen[k]))

    W_ART = bytes.fromhex(
        "230023" "230023" "230023" "232323" "232323" "232323"
        "303202" "303202" "002300" "002300" "000000" "000000")
    px_rows = [[a & 0xF, a >> 4, b & 0xF, b >> 4, c & 0xF, c >> 4]
               for a, b, c in zip(W_ART[0::3], W_ART[1::3], W_ART[2::3])]
    conflicts = []
    for r in range(11):
        cf = straddle_conflict(clean_nibbles(px_rows[r]), clean_nibbles(px_rows[r + 1]))
        if cf:
            conflicts.append((r, cf))
    print("straddle conflicts over W rows 0-10: %d" % len(conflicts))
    for r, cf in conflicts[:4]:
        print("  rows %d/%d: window+%d prev-pinned=%#x next-pinned=%#x"
              % (r, r + 1, cf[0], cf[1], cf[2]))
    if bad == 0 and conflicts:
        print("VERDICT: window law deterministic (slope 3); inverse encoding "
              "ALGEBRAICALLY UNSOLVABLE (straddled byte disjoint); art-side "
              "route falsified.")
        return 0
    print("VERDICT: inconclusive")
    return 1


if __name__ == "__main__":
    sys.exit(main())