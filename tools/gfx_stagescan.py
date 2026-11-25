#!/usr/bin/env python3
"""gfx_stagescan.py - two byte-exact checks on the painted tile-art stages.

`overlaps`  no two hex rows in any patches/*.tsv declare ROM spans that collide
            (a shared range means two painters overwrite each other silently).
`diff BASE SCRATCH`
            every byte the scratch changes against the JP base must fall inside one
            declared row - the proof that a painter touched its cells and nothing else
            (stronger than eyeballing a read-back sheet).

    python3 tools/gfx_stagescan.py overlaps
    python3 tools/gfx_stagescan.py diff "rom/Hikaru no Go (Japan).gba" work/gfx/p49/scratch.gba
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows():
    """(file, offset, length) for every hex-payload row in every stage."""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "patches", "*.tsv"))):
        for ln in open(path, encoding="utf-8"):
            if ln.startswith("#") or not ln.strip():
                continue
            f = ln.rstrip("\n").split("\t")
            if len(f) < 3:
                continue
            try:
                out.append((os.path.basename(path), int(f[0]), len(bytes.fromhex(f[1]))))
            except ValueError:  # not a hex payload row
                continue
    return out


def overlaps():
    spans = sorted(((o, o + n, p) for p, o, n in rows()), key=lambda s: (s[0], s[1]))
    bad = 0
    for (a0, a1, pa), (b0, b1, pb) in zip(spans, spans[1:]):
        if b0 < a1:
            print("OVERLAP %s:%06X-%06X  vs  %s:%06X-%06X" % (pa, a0, a1, pb, b0, b1))
            bad += 1
    print("%d stage rows, %d collisions" % (len(spans), bad))
    return bad


def merge(spans):
    """Sort and coalesce (start, end) spans.

    Adjacent rows are often one canvas painted in two records, so a changed run may
    straddle their seam: containment has to be against the merged union, not one row.
    """
    out = []
    for o, e in sorted(spans):
        if out and o <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([o, e])
    return out


def outside(base, scratch, merged):
    """(offset, length) for each changed run of SCRATCH vs BASE not inside MERGED."""
    runs, bad, i = 0, [], 0
    while i < len(base):
        if base[i] == scratch[i]:
            i += 1
            continue
        j = i
        while j < len(base) and base[j] != scratch[j]:
            j += 1
        runs += 1
        if not any(o <= i and j <= e for o, e in merged):
            bad.append((i, j - i))
        i = j
    return runs, bad


def diff(base_path, scratch_path):
    base, scratch = open(base_path, "rb").read(), open(scratch_path, "rb").read()
    if len(base) != len(scratch):
        raise SystemExit("different sizes: %d vs %d" % (len(base), len(scratch)))
    merged = merge((o, o + n) for p, o, n in rows())
    runs, outside_runs = outside(base, scratch, merged)
    changed = sum(1 for a, b in zip(base, scratch) if a != b)
    print("%d changed runs (%d bytes); %d fall outside a declared stage row"
          % (runs, changed, len(outside_runs)))
    for off, n in outside_runs[:20]:
        print("  outside: %06X+0x%X" % (off, n))
    return len(outside_runs)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "overlaps"
    sys.exit(1 if (overlaps() if cmd == "overlaps" else diff(sys.argv[2], sys.argv[3])) else 0)
