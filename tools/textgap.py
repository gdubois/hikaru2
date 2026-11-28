#!/usr/bin/env python3
"""textgap.py - extracted slots with no EN overlay, minus sanctioned exclusions.

Every ptr/rec/inline row in text/*.tsv with non-empty jp must carry a row in
text/EN/slots.tsv, except the sanctioned keep-JP classes: the 21 LOW_KEEP rows
(tests/test_enwidth.py), the 35 label-pool rows of 687404 (digits, kanji
counters, 洪秀英 - pass-21 controller ruling), the 3 nigiri rows 6D0498 (the JP
ROM already ships them in English) and the 6D7774 single-control-byte stubs.
Prints the remaining gap; exit 1 unless it is empty.

    python3 -X utf8 tools/textgap.py
"""
import glob
import os
import sys

from slots import LOW_KEEP, read_slots

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP_EXTRA = {int(x, 16) for x in """687408 687594 687598 68759C 6875A0 6875A4 6875A8 6875AC
6875B0 6875B4 6875B8 6875C0 6875C4 6875C8 6875CC 6875D0 6875D4 6875D8 6875DC 6875E0 6875E4
6875EC 6875F0 6875F4 687788 68778C 687790 687794 687798 68779C 6877A0 6877A4 6877A8 6877AC
6877B0 6D0498 6D04DC 6D0520""".split()}
# the 6D7774 stubs: a lone control byte (the extractor's [XX] form) is an engine
# control-code argument, never translatable text (pass-12 ruling)
STUBS = os.path.join(ROOT, "text", "6D7774.tsv")


def main():
    en = {s for s, _ in read_slots(os.path.join(ROOT, "text", "EN", "slots.tsv"))}
    keep = {int(x, 16) for x in LOW_KEEP} | KEEP_EXTRA
    stub_slots = set()
    gap = []
    for path in sorted(glob.glob(os.path.join(ROOT, "text", "*.tsv"))):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or line.startswith("kind"):
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) < 5 or not c[1] or not c[4] or c[0] not in ("ptr", "rec", "inline"):
                continue
            slot = int(c[1], 16)
            if path == STUBS:
                stub_slots.add(slot)
            if slot not in en and slot not in keep:
                gap.append((slot, path, c[4]))
    stub_gap = [g for g in gap if g[1] != STUBS]
    for slot, path, jp in gap:
        print(f"0x{slot:06X}\t{os.path.basename(path)}\t{jp}")
    print(f"gap {len(gap)} (of which {len(gap) - len(stub_gap)} are {len(stub_slots)} "
          f"6D7774 stubs); rest open: {len(stub_gap)}")
    sys.exit(1 if stub_gap else 0)


if __name__ == "__main__":
    main()
