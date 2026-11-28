"""jp_backlog.py - inventory of corpus slots that still show Japanese.

    python3 -X utf8 tools/jp_backlog.py [--out docs/re/jp-backlog.tsv]

A slot is done when text/EN/slots.tsv has a non-empty row for it. The overlay
carries legacy short-form addresses (0x2E018 == 0x02E018), so compare ints.
Verdicts already in the old file are kept; new rows start as `copy`. The
copy/leave judgement stays human - this tool only lists what still needs one.
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slots import read_slots  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def jp_slots(textdir):
    out = {}
    for path in sorted(glob.glob(os.path.join(textdir, "*.tsv"))):
        table = os.path.basename(path)[:-4]
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or line.startswith("kind"):
                    continue
                c = line.rstrip("\n").split("\t")
                if len(c) < 5 or c[0] not in ("ptr", "rec") or not c[1]:
                    continue
                jp = c[4].encode().decode("unicode_escape")
                if not any(ord(ch) >= 0x3000 for ch in jp):
                    continue  # ASCII, or pictograph/digit literals only
                out.setdefault(int(c[1], 16), (table, c[4]))
    return out


def main():
    ap = argparse.ArgumentParser(prog="jp_backlog.py")
    ap.add_argument("--text", default=os.path.join(ROOT, "text"))
    ap.add_argument("--en", default=os.path.join(ROOT, "text", "EN", "slots.tsv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "re", "jp-backlog.tsv"))
    a = ap.parse_args()

    old = {}
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8") as f:
            for line in f:
                c = line.rstrip("\n").split("\t")
                if len(c) >= 4 and c[0].startswith("0x"):
                    old[int(c[0], 16)] = c[3]

    en = {slot: value for slot, value in read_slots(a.en) if value.strip()}
    rows = jp_slots(a.text)
    keep = {slot: v for slot, v in rows.items() if slot not in en}
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("slot\ttable\tjp\tverdict\n")
        for slot in sorted(keep):
            table, jp = keep[slot]
            f.write("0x%06X\t%s\t%s\t%s\n" % (slot, table, jp, old.get(slot, "copy")))
    print("%d slots still showing JP -> %s" % (len(keep), a.out))


if __name__ == "__main__":
    main()
