#!/usr/bin/env python3
"""Which ROM bytes paint the screen? Paint sentinel palette indices into ROM tile
windows and read them back off ONE frame, so an art region maps in a handful of cold
boots instead of one boot per window (tools/mgba_sweep.py).

    python3 tools/sentinel.py "build/Hikaru no Go (English).gba" \
        --route tools/routes/freeplay.txt --shot 13850 \
        --from 0x4F53D0 --to 0x4F5BF0 --step 0x20

Every 4bpp window in the range gets all its nibbles set to one of the 15 opaque
palette indices, cycling, so at most 15 windows share one boot. A screen pixel whose
colour belongs to exactly one index across all palette banks is credited to the window
carrying that index, which prints the same "0xOFF +0xLEN px bbox" lines as the sweep
plus a summary. Windows holding compressed data or code do not survive the nibble fill
and report nothing; tools/mgba_sweep.py's fill diff still finds those.
"""
from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterable, Sequence
from typing import NamedTuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

INDEXES: tuple[int, ...] = tuple(range(1, 16))  # opaque 4bpp palette indices
TILE = 0x20  # one 8x8 4bpp tile
PALETTE = "palette"


class Hit(NamedTuple):
    """Screen evidence for one ROM window: pixel count and bounding box."""

    offset: int
    px: int
    box: tuple[int, int, int, int]


def batches(offsets: Iterable[int],
            indexes: Sequence[int] = INDEXES) -> list[list[tuple[int, int]]]:
    """Group ROM window offsets into cold-boot batches, one sentinel index each.

    Args:
        offsets: window start offsets to probe.
        indexes: palette indices used as sentinels; batch size is len(indexes).

    Returns:
        Batches of (offset, index) pairs; no index repeats inside a batch.
    """
    out: list[list[tuple[int, int]]] = []
    for offset in offsets:
        if not out or len(out[-1]) == len(indexes):
            out.append([])
        out[-1].append((offset, indexes[len(out[-1])]))
    return out


def paint(rom: bytes, batch: Sequence[tuple[int, int]], size: int = TILE) -> bytearray:
    """Return ROM with every window's 4bpp nibbles set to its sentinel index."""
    out = bytearray(rom)
    for offset, index in batch:
        out[offset:offset + size] = bytes([index | index << 4]) * size
    return out


def color_indexes(palette: bytes) -> dict[int, set[int]]:
    """Packed 5-bit colour -> the 4bpp indices that any palette bank can render it as.

    Args:
        palette: whole GBA palette, 5-5-5 BGR entries (BG banks then OBJ banks).

    Returns:
        {r << 16 | g << 8 | b: indices}; index 0 (transparent) never appears.
    """
    got: dict[int, set[int]] = {}
    for slot in range(len(palette) // 2):
        index = slot % 16
        if index == 0:
            continue
        lo, hi = palette[2 * slot], palette[2 * slot + 1]
        r, g = lo & 0x1F, (lo >> 5) | (hi & 3) << 3
        b = (hi >> 2) & 0x1F  # GBA colour is 5-5-5 BGR: blue starts at bit 10
        got.setdefault(r << 16 | g << 8 | b, set()).add(index)
    return got


def marks(pixels: np.ndarray, base: np.ndarray,
          colors: dict[int, set[int]]) -> dict[int, np.ndarray]:
    """Sentinel index -> mask of pixels the paint moved to that index's colour.

    Args:
        pixels: HxWx3 uint8 screenshot of the painted ROM.
        base: same frame of the unpainted ROM, so pixels the paint did not move do
            not get credited just because they already had a sentinel colour.
        colors: from color_indexes().
    """
    keys = ((pixels[..., 0].astype(np.int32) >> 3) << 16
            | ((pixels[..., 1].astype(np.int32) >> 3) << 8)
            | (pixels[..., 2].astype(np.int32) >> 3))
    unique, inverse = np.unique(keys, return_inverse=True)
    label = np.full(unique.size, -1, dtype=np.int32)
    for position, key in enumerate(unique.tolist()):
        found = colors.get(int(key))
        if found and len(found) == 1:
            label[position] = next(iter(found))
    tagged = label[inverse.reshape(keys.shape)]
    tagged[~np.any(pixels != base, axis=2)] = -1  # only pixels the paint moved
    return {int(index): tagged == index
            for index in set(np.unique(tagged).tolist()) - {-1}}


def hits(batch: Sequence[tuple[int, int]], marked: dict[int, np.ndarray]) -> list[Hit]:
    """Credit each unambiguous pixel mask back to the window that painted it."""
    out = []
    for offset, index in batch:
        mask = marked.get(index)
        if mask is None or not mask.any():
            continue
        rows, cols = np.nonzero(mask)
        out.append(Hit(offset, int(mask.sum()),
                       (int(cols.min()), int(rows.min()), int(cols.max()) + 1,
                        int(rows.max()) + 1)))
    return out


def main() -> int:
    """Map every window in the range to its screen box, one boot per 15 windows."""
    # inside main: pytest must be able to import this module without the mgba shim
    from mgba_run import Session, plan_of
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--shot", type=int, required=True)
    ap.add_argument("--from", dest="frm", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--to", dest="to", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--step", type=lambda x: int(x, 0), default=TILE)
    args = ap.parse_args()
    if args.step % TILE:
        print(f"--step {args.step} is not a whole 4bpp tile", file=sys.stderr)
        return 2

    rom = open(args.rom, "rb").read()
    plan = plan_of(args.route)
    groups = batches(range(args.frm, args.to, args.step))
    os.makedirs("work/gfx", exist_ok=True)
    tmp = f"work/gfx/sentinel_tmp_{os.getpid()}.gba"
    with open(tmp, "wb") as handle:  # base frame: same boot, nothing painted
        handle.write(rom)
    base = next(Session(tmp, plan).run([args.shot]), None)
    if base is None:
        print(f"{args.route}: never reached frame {args.shot}", file=sys.stderr)
        return 1
    basepx = np.asarray(base.image)
    found = 0
    for group in groups:
        with open(tmp, "wb") as handle:
            handle.write(paint(rom, group, args.step))
        session = Session(tmp, plan)
        frame = next(session.run([args.shot], [PALETTE]), None)
        if frame is None:
            print(f"{args.route}: never reached frame {args.shot}", file=sys.stderr)
            return 1
        marked = marks(np.asarray(frame.image), basepx,
                       color_indexes(frame.memory[PALETTE]))
        got = hits(group, marked)
        for hit in got:
            print(f"0x{hit.offset:06X} +0x{args.step:-6X} {hit.px:6d} px  bbox {hit.box}",
                  flush=True)
            found += 1
        if not got:
            print(f"  batch {group[0][0]:#x}: no window moved a pixel to a colour "
                  f"owned by one index ({len(marked)} indices seen)", file=sys.stderr)
    print(f"{sum(len(g) for g in groups)} windows, {len(groups) + 1} boots, "
          f"{found} on screen", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
