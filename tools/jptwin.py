"""Find text pointers that still aim at Japanese, with the English its twin ships.

Usage: python3 -X utf8 tools/jptwin.py [--emit]   (default ROM: rom/<base>)

Two sources of unfinished pointers, both keyed on strings the extraction already
translated on some *other* slot, so the English value is known:

  model   a slot in the extraction TSVs (text/*.tsv) with no text/EN/slots.tsv row;
  scan    an aligned 0x08000000|offset value in the ROM whose target is an extracted
          JP string but which no TSV owns - the table and record passes claim a
          string once, so every other slot reaching it is invisible to them.

`--emit` prints the `slot<TAB>english` rows (raw bytes of the twin's row) to append
to text/EN/slots.tsv; without it the list is printed commented. Strings with no twin
are MISS rows for hand translation. `textex.py coverage` is pad accounting, not a
leftover report - it says nothing about untranslated slots.
"""
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")

BASE = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")

JP_RE = re.compile(r"[\u3041-\u30ff\u4e00-\u9fff\uff66-\uff9f]")


def tsv_rows():
    """(slot, target, jp) for every extracted row."""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "text", "*.tsv"))):
        with open(path, encoding="utf-8") as fh:
            for row in fh:
                if row.startswith("#") or row.startswith("kind\t"):
                    continue
                f = row.rstrip("\n").split("\t")
                if len(f) < 5:
                    continue
                try:
                    out.append((int(f[1], 16), int(f[2], 16), f[4]))
                except ValueError:
                    continue
    return out


def en_rows():
    """(slot, raw english) for every text/EN/slots.tsv row, value verbatim."""
    out = []
    with open(os.path.join(ROOT, "text", "EN", "slots.tsv"), encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            out.append((int(line.split("\t", 1)[0], 16), line.split("\t", 1)[1]))
    return out


def leftovers(rom):
    """([slot, jp, english], [slot, jp]) for pointers still pointing at JP."""
    rows = tsv_rows()
    jp_by_target = {t: j for _, t, j in rows}
    by_slot = {s: j for s, _, j in rows}
    en = en_rows()
    have = {s for s, _ in en}
    twin = {}
    for slot, value in en:
        if slot in by_slot and JP_RE.search(by_slot[slot]):
            twin.setdefault(by_slot[slot], value)
    todo = {s: j for s, j in by_slot.items() if s not in have and JP_RE.search(j)}
    for off in range(0, len(rom) - 4, 4):
        v = struct.unpack_from("<I", rom, off)[0]
        if v & 0xFF000000 != 0x08000000:
            continue
        src = jp_by_target.get(v & 0x00FFFFFF)
        if src is not None and JP_RE.search(src) and off not in by_slot and off not in have:
            todo.setdefault(off, src)
    ready = [(s, j, twin[j]) for s, j in sorted(todo.items()) if j in twin]
    miss = [(s, j) for s, j in sorted(todo.items()) if j not in twin]
    return ready, miss


def main():
    emit = "--emit" in sys.argv
    path = next((a for a in sys.argv[1:] if not a.startswith("-")), BASE)
    ready, miss = leftovers(open(path, "rb").read())
    print(f"# {len(ready)} slots take a twin's English, {len(miss)} have no twin")
    for slot, jp, value in ready:
        print(f"0x{slot:06X}\t{value}" if emit else f"# 0x{slot:06X}\t{value}  <- {jp[:36]!r}")
    for slot, jp in miss:
        print(f"# MISS 0x{slot:06X} jp {jp!r}")


if __name__ == "__main__":
    main()
