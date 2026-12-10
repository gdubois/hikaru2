"""jp_backlog.py - inventory of corpus slots that still show Japanese.

    python3 -X utf8 tools/jp_backlog.py [--out docs/re/jp-backlog.tsv]

A slot is translated when text/EN/slots.tsv has a non-empty row for it. A
present-but-empty row is the documented blank convention (slots.tsv: textins
repoints the slot to a 1-byte NUL, proven pass 80), so such a slot is
auto-classified `blank` - it renders blank, not Japanese, and needs no human
verdict. Only a slot with no EN row at all starts as `copy`. The overlay
carries legacy short-form addresses (0x2E018 == 0x02E018), so compare ints.
Verdicts already in the old file are always kept.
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
                if len(c) < 5 or not c[1]:
                    continue
                if not any(ord(ch) >= 0x3000 for ch in c[4]):
                    continue  # ASCII, or pictograph/digit literals only
                out.setdefault(int(c[1], 16), (table, c[4]))
    return out


def classify(rows, en_values, old):
    """{slot: verdict} for JP slots that have no non-empty EN translation.

    rows:      {slot: (table, jp)} as returned by jp_slots().
    en_values: {slot: value} from read_slots(), including the present-but-empty
               rows that signal the blank convention.
    old:       {slot: verdict} preserved from the previous output file.

    A present-but-empty EN row means textins repoints the slot to a 1-byte NUL
    (the blank convention, proven pass 80), so it defaults to `blank`; a slot
    with no EN row at all is unprocessed and defaults to `copy`. Verdicts
    already in `old` win, so re-running is idempotent.
    """
    out = {}
    for slot in rows:
        value = en_values.get(slot)
        if value is not None and value.strip():
            continue  # translated -> done, not backlog
        out[slot] = old.get(slot, "blank" if value is not None else "copy")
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

    en_values = dict(read_slots(a.en))  # keeps present-but-empty rows (blank convention)
    rows = jp_slots(a.text)
    verdicts = classify(rows, en_values, old)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("slot\ttable\tjp\tverdict\n")
        for slot in sorted(verdicts):
            table, jp = rows[slot]
            f.write("0x%06X\t%s\t%s\t%s\n" % (slot, table, jp, verdicts[slot]))
    n_blank = sum(1 for s in verdicts if s in en_values)
    n_copy = sum(1 for v in verdicts.values() if v == "copy")
    print("%d JP slots without a translation -> %s: %d blank by convention, %d need a verdict"
          % (len(verdicts), a.out, n_blank, n_copy))


if __name__ == "__main__":
    main()
