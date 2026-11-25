#!/usr/bin/env python3
"""txtmap.py - map a dump's text architecture: SJIS run regions, delimiting, pointer tables.

Prints the run count and span, the busiest 64 KiB banks, how runs are delimited (gap
histogram, NUL before/after), how many 4-byte GBA-form slots point at run starts, and the
inventory of pointer tables (>= 4 consecutive slots). Writes a TSV of those tables.

  python3 -X utf8 tools/txtmap.py "rom/Hikaru no Go 2 (Japan).gba" --tsv work/g2recon/tables.tsv

Read the numbers, don't trust one of them alone: SJIS scanning also fires on tile art and
on any binary that happens to pair lead/trail bytes, and a table is only the subset of
pointers that happen to sit side by side - game 2 has 6882 slots into SJIS runs but only
1104 of them are in runs of >= 4, the rest live in code literal pools and record headers.
"""
import argparse
import collections

LEAD = set(range(0x81, 0xA0)) | set(range(0xE0, 0xEB))


def main():
    ap = argparse.ArgumentParser(prog="txtmap.py")
    ap.add_argument("rom")
    ap.add_argument("--tsv", default="work/txtmap/tables.tsv")
    ap.add_argument("--min-chars", type=int, default=4)
    a = ap.parse_args()

    data = open(a.rom, "rb").read()
    N = len(data)

    def lead(i):
        return data[i] in LEAD and i + 1 < N and (0x40 <= data[i + 1] <= 0x7E or 0x80 <= data[i + 1] <= 0xFC)

    runs = []
    i = 0
    while i < N - 8:
        if lead(i):
            j, chars = i, 0
            while j < N - 1 and lead(j):
                j += 2
                chars += 1
            if chars >= a.min_chars:
                runs.append((i, j, chars))
            i = j
        else:
            i += 1
    print(f"SJIS runs >= {a.min_chars} chars: {len(runs)}  span 0x{runs[0][0]:06X}-0x{runs[-1][1]:06X}")

    bins, byt = collections.Counter(), collections.Counter()
    for s, e, _ in runs:
        bins[s >> 16] += 1
        byt[s >> 16] += e - s
    print("\nbusiest 64 KiB regions (runs / SJIS bytes):")
    for b, n in bins.most_common(18):
        print(f"  0x{b << 16:06X}  {n:5d} runs  {byt[b]:7d} B")

    gaps = collections.Counter()
    for (s0, e0, _), (s1, _, _) in zip(runs, runs[1:]):
        gaps[min(s1 - e0, 999)] += 1
    print("\ngap between consecutive runs (bytes of non-SJIS between them), top 12:")
    for g, n in gaps.most_common(12):
        print(f"  {g:4d}  {n}")

    after = sum(1 for _, e, _ in runs if e < N and data[e] == 0)
    before = sum(1 for s, _, _ in runs if s and data[s - 1] == 0)
    print(f"runs followed by 0x00: {after}/{len(runs)}   preceded by 0x00: {before}/{len(runs)}")

    starts = {s for s, _, _ in runs}
    hits = []
    for slot in range(0, N - 4, 4):
        v = int.from_bytes(data[slot:slot + 4], "little")
        if 0x08000000 <= v < 0x09000000 and (v - 0x08000000) in starts:
            hits.append((slot, v - 0x08000000))
    print(f"\ngba-form slots at run starts: {len(hits)}")
    tables, cur = [], []
    for slot, off in sorted(hits):
        if cur and slot == cur[-1][0] + 4:
            cur.append((slot, off))
        else:
            if len(cur) >= 4:
                tables.append(cur)
            cur = [(slot, off)]
    if len(cur) >= 4:
        tables.append(cur)
    pointed = {o for t in tables for _, o in t}
    print(f"tables >= 4 slots: {len(tables)}  pointed slots: {sum(len(t) for t in tables)}"
          f"  pointed runs: {len(pointed)}  unpointed runs: {len(runs) - len(pointed)}")

    with open(a.tsv, "w", encoding="utf-8") as fh:
        fh.write("table_start\ttable_end\tslots\ttarget_min\ttarget_max\tfirst_string\n")
        for t in tables:
            s0, e0 = t[0][0], t[-1][0] + 4
            tg = [o for _, o in t]
            s = data[t[0][1]:t[0][1] + 60].split(b"\x00")[0]
            try:
                txt = s.decode("shift_jis")
            except UnicodeDecodeError:
                txt = repr(s)
            fh.write(f"0x{s0:06X}\t0x{e0:06X}\t{len(t)}\t0x{min(tg):06X}\t0x{max(tg):06X}\t{txt}\n")
    print(f"wrote {a.tsv}")

    tb = collections.Counter((t[0][0] >> 16) for t in tables)
    print("table bins:", {f"0x{k << 16:06X}": v for k, v in tb.most_common(12)})
    same = sum(1 for t in tables if abs((t[0][1] >> 20) - (t[0][0] >> 20)) <= 1)
    print(f"tables whose first target is in the same 1 MiB as the table: {same}/{len(tables)}")


if __name__ == "__main__":
    main()
