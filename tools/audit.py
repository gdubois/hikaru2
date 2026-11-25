#!/usr/bin/env python3
"""Whole-build byte audit: what the patch changes, and whether every change is declared.

build.py gates the gfx stages (old-bytes drift assert + a declared-run assert), but the
text2 stages write wherever a record's max_len reaches - which is how one corrupt row ate
the next record's bytes, and how a stale free-area floor let the second insert stage write
over the first stage's strings. This checks the chain from the outside:

  1. every byte the build changes past the v0.3 text patch sits in a declared write
     (a text row's record span, the free area, or a gfx run);
  2. text record spans never overlap each other, in the same file or across files, and
     never reach past the free area;
  3. free-area strings sit where the insert chain puts them, stay terminated, and every
     repointed pointer decodes back to its EN;
  4. no gfx run lands on a text record or on the free area.

Usage: python -X utf8 tools/audit.py [-v]
Exit 0 with no findings, 1 with findings (tests/test_audit.py gates this).
"""
import ast
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import text2  # noqa: E402

BASE = os.path.join(ROOT, "..", "rom", "Hikaru no Go (Japan).gba")
BUILT = os.path.join(ROOT, "..", "build", "Hikaru no Go (English).gba")
TEXT_PATCH = os.path.join(ROOT, "..", "patches", "hikago_v0.3_text.bps")
TEXT_TSVS = ("text/untranslated.tsv", "text/script.tsv")


def ranges_of(a, b):
    """[start, end) ranges where a and b differ (same length inputs)."""
    out, start = [], None
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y and start is None:
            start = i
        elif x == y and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(a)))
    return out


def text_rows():
    """Declared text writes: (tsv, off, max_len, en, ptrs, in_place)."""
    rows = []
    for tsv in TEXT_TSVS:
        for off_s, max_s, _jp, en, ptrs_s in text2.read_tsv(os.path.join(ROOT, "..", tsv)):
            if not en.strip():
                continue
            rows.append((tsv, int(off_s, 16), int(max_s), en,
                         [int(x, 16) for x in ptrs_s.split()],
                         len(en.encode("shift_jis")) + 1 <= int(max_s)))
    return rows


def gfx_stages():
    """build.py's own GFX_STAGES tuple - one list, no second copy to drift."""
    src = open(os.path.join(ROOT, "..", "build.py"), encoding="utf-8").read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "GFX_STAGES":
            return tuple(ast.literal_eval(node.value))
    raise AssertionError("build.py defines no GFX_STAGES tuple")


def gfx_runs():
    runs = []
    for stage in gfx_stages():
        for n, row in enumerate(open(os.path.join(ROOT, "..", stage), encoding="utf-8"), 1):
            if not row.strip() or row.startswith("#"):
                continue
            off, old, _new = row.rstrip("\n").split("\t")
            runs.append((stage, n, int(off), int(off) + len(bytes.fromhex(old))))
    return runs


def main(verbose=False):
    for p in (BASE, BUILT):
        if not os.path.exists(p):
            print("audit skipped: %s missing" % p)
            return 0
    with tempfile.NamedTemporaryFile(suffix=".gba", delete=False) as tmp:
        v03path = tmp.name
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "shared", "tools", "bps.py"), "apply",
                        BASE, TEXT_PATCH, v03path], check=True,
                       capture_output=True)
        v03 = open(v03path, "rb").read()
    finally:
        os.unlink(v03path)
    built = open(BUILT, "rb").read()
    rows, runs = text_rows(), gfx_runs()
    free_start = text2.free_at(v03)
    problems = []

    # 1. every changed byte sits in a declared write: a record span, an overflow row's
    #    pointer slots, the free area, or a gfx run
    declared = bytearray(len(built))
    for _tsv, off, max_len, _en, ptrs, ip in rows:
        declared[off:off + max_len] = b"\1" * max_len
        if not ip:
            for p in ptrs:
                declared[p:p + 4] = b"\1" * 4
    declared[free_start:] = b"\1" * (len(built) - free_start)
    for _stage, _n, a, b in runs:
        declared[a:b] = b"\1" * (b - a)
    for a, b in ranges_of(v03, built):
        if not any(declared[i] for i in range(a, b)):
            problems.append("undeclared write 0x%X-0x%X (%d B)" % (a, b, b - a))

    # 2. text record spans: declared once, never overlapping, never past the free area
    by_off = sorted((off, off + max_len, tsv, en) for tsv, off, max_len, en, _p, _i in rows)
    for (a0, a1, t0, e0), (b0, b1, t1, e1) in zip(by_off, by_off[1:]):
        if b0 == a0:
            problems.append("record %06X declared twice: %s and %s" % (a0, t0, t1))
        elif b0 < a1:
            problems.append("record spans overlap: %s %06X %r / %s %06X %r"
                            % (t0, a0, e0, t1, b0, e1))
        if a1 > free_start:
            problems.append("record %s %06X (len %d) reaches past the free area 0x%X"
                            % (t0, a0, a1 - a0, free_start))

    # 3. free area: chain position, terminators, pointers decode
    cur, placed = free_start, []
    for tsv, off, max_len, en, ptrs, ip in rows:
        if ip:
            continue
        data = en.encode("shift_jis") + b"\0"
        placed.append((tsv, off, en, cur, data, ptrs))
        cur += len(data)
    if cur > len(built):
        problems.append("free area exhausted: %d B past 0x%X" % (cur - len(built), free_start))
    for tsv, off, en, at, data, ptrs in placed:
        if built[at:at + len(data)] != data:
            problems.append("free string not where the chain says: %s %06X at 0x%X: %r"
                            % (tsv, off, at, built[at:at + len(data)]))
        if not ptrs:
            problems.append("overflow row %s %06X has no pointers to repoint" % (tsv, off))
            continue
        for p in ptrs:
            tgt = int.from_bytes(built[p:p + 4], "little") - 0x08000000
            if not free_start <= tgt < len(built):
                problems.append("pointer %06X -> %s outside the free area" % (p, hex(tgt)))
                continue
            got = built[tgt:built.index(b"\0", tgt)].decode("shift_jis", "replace")
            if got != en:
                problems.append("pointer %06X -> 0x%X reads %r, expected %r" % (p, tgt, got, en))
    for tsv, off, max_len, en, _ptrs, ip in rows:
        if not ip:
            continue
        ink = built[off:off + max_len].split(b"\0")[0]
        if ink.decode("shift_jis", "replace") != en:
            problems.append("in-place record %s %06X reads %r, expected %r"
                            % (tsv, off, ink, en))

    # 4. gfx runs must not land on a text record or in the free area
    for stage, n, a, b in runs:
        if b > free_start:
            problems.append("gfx run %s:%d 0x%X-%06X reaches the free area" % (stage, n, a, b))
        for off, end, tsv, en in by_off:
            if a < end and off < b:
                problems.append("gfx run %s:%d 0x%X-%06X overlaps text record %s %06X %r"
                                % (stage, n, a, b, tsv, off, en))

    print("audit: %d text rows, %d gfx runs, %d changed ranges, free area from 0x%X"
          % (len(rows), len(runs), len(ranges_of(v03, built)), free_start))
    if verbose:
        for stage in GFX_STAGES:
            print("  %-34s %d runs" % (stage, sum(1 for s, _n, _a, _b in runs if s == stage)))
        print("  free-area strings: %d, used to 0x%X" % (len(placed), cur))
    for p in problems:
        print("  " + p)
    print("findings: %d" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main("-v" in sys.argv or "--verbose" in sys.argv))
