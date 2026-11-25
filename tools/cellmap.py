#!/usr/bin/env python3
"""Cell -> tile report for the room scene, from a match/sweep table.

    python3 tools/cellmap.py room_match.txt 72,4,32,28 [box ...]

Line formats accepted:
  match:  `0x5C5640    0 -> 72,8`            (tools/hg04_sheet.py --match)
  sweep:  `0x5C5640  128 px  4 cells`       (ignored; use the TSV instead)
Prints, for each box, the 8 px cells inside it and every ROM tile that paints each.
"""
from __future__ import annotations

import collections
import sys


def main() -> int:
    table, *boxes = sys.argv[1:]
    cellmap: dict[tuple[int, int], list[str]] = collections.defaultdict(list)
    for line in open(table):
        if not line.startswith("0x") or "->" not in line:
            continue
        head, cell = line.split("->")
        off, idx = head.split()
        x, y = (int(v) for v in cell.strip().split(","))
        cellmap[(x, y)].append(f"{off}(t{idx})")
    for box in boxes:
        x, y, w, h = (int(v) for v in box.split(","))
        print(f"# box {box}")
        for cy in range(y // 8 * 8, y + h, 8):
            row = []
            for cx in range(x // 8 * 8, x + w, 8):
                row.append(f"{cx},{cy}=" + ",".join(cellmap.get((cx, cy), ["?"])))
            print("  " + " ".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
