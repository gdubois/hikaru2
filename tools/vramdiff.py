#!/usr/bin/env python3
"""vramdiff.py - diff two VRAM dumps and report the changed byte runs.

The pass-130 live vramfull reader dumps the CPU-side VRAM window (0x18000 bytes,
base VRAM 0x06000400) per frame. Narrow-name RE keeps comparing frames across a
typing run (e.g. idle vs mid-typing) to find where the pill glyph tiles land.
A raw byte diff is noisy: one glyph band changes as a few runs separated by
unchanged gaps. changed_runs() merges differing bytes into runs separated by at
most --gap unchanged bytes, which is the shape a tile band has.

  python3 -X utf8 tools/vramdiff.py OLD BIN NEW BIN [--gap 8] [--width 16]

Prints one line per run: offset from the dump start (add the dump's VRAM base
for a VRAM address), length, and the hex bytes of the first width bytes.
"""
import argparse


def changed_runs(old, new, gap=8):
    """Return [(start, end), ...] runs of differing bytes, merging gaps < gap.

    end is exclusive. Runs of differing bytes separated by fewer than `gap`
    equal bytes count as one run (a tile band with unchanged padding inside).
    """
    if len(old) != len(new):
        raise ValueError("dumps differ in length: %d vs %d" % (len(old), len(new)))
    raw = [i for i in range(len(old)) if old[i] != new[i]]
    runs = []
    for i in raw:
        if runs and i - runs[-1][1] < gap:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    return [(s, e) for s, e in runs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--gap", type=int, default=8)
    ap.add_argument("--width", type=int, default=16)
    args = ap.parse_args()
    with open(args.old, "rb") as f:
        old = f.read()
    with open(args.new, "rb") as f:
        new = f.read()
    for s, e in changed_runs(old, new, args.gap):
        print("%06X len %d: %s" % (s, e - s, new[s:min(e, s + args.width)].hex()))


if __name__ == "__main__":
    main()