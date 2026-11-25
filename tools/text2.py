"""Second-text-set tools: the SJIS strings v0.3 left untranslated.

  python3 tools/text2.py extract BUILT jp_ptrs.txt OUT.tsv
  python3 tools/text2.py insert  BUILT IN.tsv OUT
  python3 tools/text2.py selftest

extract: reads a jp_left.py --gba-ptrs listing (rows `OFF  NB  TEXT  <- PTRS`),
keeps only rows with pointers, decodes each full record (up to the next NUL)
as Shift-JIS, measures max_len = bytes until the next non-zero byte (records
abut inside their block), writes TSV:
  offset<TAB>max_len<TAB>jp<TAB>en<TAB>ptrs   (ptrs = space-separated hex
  locations of the 4-byte GBA pointers; en empty = leave row alone)

insert: writes `en` as Shift-JIS + NUL at each offset, NUL-pads to max_len.
If en doesn't fit in place, it goes to the free area at the end of the ROM (chained past
whatever the previous insert stage put there) and every
pointer in the row is repointed (values verified to reference the old string).
Byte-for-byte round trip with en=jp is asserted by selftest.
"""
import re
import struct
import sys

TSV_COLS = 5
FREE = 0x7FC748  # floor: 0x7FC730 + 24 = the last used record (岸本薫); ROM end is NUL from here


def free_at(rom):
    """Where the next overflow string goes: one byte past the start of the trailing NUL
    run, so the string already there keeps its terminator, never below FREE. build.py runs
    two insert stages over the same ROM, so the second chains past the first's overflow
    strings - with a fixed FREE the second wrote on top of the first."""
    i = len(rom)
    while i and rom[i - 1] == 0:
        i -= 1
    return max(i + 1, FREE)


def load_ptrs(path):
    out = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"0x([0-9a-fA-F]{6})\s+\d+B\s+(.+?)\s+<-\s+(.*)$", line)
        if m:
            out.append((int(m.group(1), 16), [int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{6})", m.group(3))]))
    return out


def extract(built, ptrs_file, tsv):
    rom = open(built, "rb").read()
    rows = []
    for off, ptrs in load_ptrs(ptrs_file):
        end = off
        while end < len(rom) and rom[end] != 0:
            end += 1
        try:
            jp = rom[off:end].decode("shift_jis")
        except UnicodeDecodeError:
            continue  # garbage/false-positive run
        if len(jp) < 2:
            continue
        nxt = end + 1
        while nxt < len(rom) and rom[nxt] == 0:
            nxt += 1
        rows.append((off, nxt - off, jp, ptrs))
    with open(tsv, "w", encoding="utf-8", newline="") as f:
        for off, m, jp, ptrs in rows:
            f.write("\t".join([hex(off), str(m), jp, "", " ".join(hex(p) for p in ptrs)]) + "\n")
    print(f"{len(rows)} rows -> {tsv}")


def read_tsv(tsv):
    rows = []
    for line in open(tsv, encoding="utf-8"):
        if not line.strip():
            continue
        parts = line.rstrip("\n").split("\t")
        assert len(parts) == TSV_COLS, f"bad column count in {tsv}: {parts!r}"
        rows.append(parts)
    return rows


def insert(built, tsv, out):
    rom = bytearray(open(built, "rb").read())
    free = free_at(rom)
    for off_s, max_s, jp, en, ptrs_s in read_tsv(tsv):
        off, max_len = int(off_s, 16), int(max_s)
        if not en.strip():
            continue
        data = en.encode("shift_jis")
        if len(data) + 1 <= max_len:
            rom[off:off + max_len] = data + b"\0" * (max_len - len(data))
            continue
        # repoint: place in free area, fix every verified pointer
        ptrs = [int(x, 16) for x in ptrs_s.split()]
        if not ptrs:
            raise SystemExit(f"0x{off:06X}: en needs {len(data)+1}B, only {max_len}B, no pointers to repoint")
        want = struct.pack("<I", 0x08000000 + off)
        for p in ptrs:
            if rom[p:p + 4] != want:
                raise SystemExit(f"0x{off:06X}: pointer at {hex(p)} does not reference the string")
        new = free
        rom[new:new + len(data) + 1] = data + b"\0"
        free += len(data) + 1
        if free > len(rom):
            raise SystemExit("free area exhausted")
        rom[off:off + max_len] = b"\0" * max_len
        for p in ptrs:
            struct.pack_into("<I", rom, p, 0x08000000 + new)
    open(out, "wb").write(bytes(rom))
    print(f"wrote {out} (free now {hex(free)})")


def selftest(built="build/Hikaru no Go (English).gba"):
    import os
    tmp = "/tmp/text2_selftest"
    os.makedirs(tmp, exist_ok=True)
    extract(built, "text/jp_ptrs2.txt", f"{tmp}/t.tsv")
    rows = read_tsv(f"{tmp}/t.tsv")
    assert rows, "extract produced no rows"
    assert all(len(r) == TSV_COLS for r in rows)
    with open(f"{tmp}/t.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("\n".join("\t".join(r[:3] + [r[2], r[4]]) for r in rows) + "\n")
    insert(built, f"{tmp}/t.tsv", f"{tmp}/t.gba")
    same = open(f"{tmp}/t.gba", "rb").read() == open(built, "rb").read()
    assert same, "round trip not byte-identical"
    print("selftest ok:", len(rows), "rows round-trip byte-identical")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "extract":
        extract(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "insert":
        insert(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "selftest":
        selftest()
    else:
        raise SystemExit("usage: text2.py extract|insert|selftest")
