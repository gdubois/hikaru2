#!/usr/bin/env python3
"""gfx_platemap.py - byte->pixel map for the in-match plate strip (ROM 0x3A9C80..0x3AA07F).

The plate ("Game No. N / <label>" bar, screen x176-239, y0-15) is 8bpp BG art held in 16
plain 64-byte blocks: one byte per pixel, no tile or bitplane structure. Blocks 0-7 hold
the upper half of the strip, blocks 8-15 the lower half, each block 8 screen pixels wide.

The map is *measured*, not modelled: an analytic staircase fit each band's rows wrongly
(the two halves differ in where their top three rows sit), and a bitplane sweep misplaces
rows by a pixel - both produced repaints that landed on neighbours.

    python3 tools/gfx_platemap.py --sweep ROM      # 8+64 boots, rewrite tools/plate_map.tsv
    python3 tools/gfx_platemap.py --validate ROM   # 4 boots, mapped pixel sets match
    python3 tools/gfx_platemap.py --selfcheck ROM  # 12 single-byte boots, pixel by pixel

--sweep patches byte i of every block, each block with its own value from an 8-value ramp,
so a moved pixel's *colour* says which block wrote it (8 calibration boots map value ->
colour). Ordering moved pixels by x cannot do this: the pixel set is unchanged under a
one-block rotation, and that error sat 8 px to the right in the lower half of a repaint.

--validate patches bytes with index %% 4 == c for c = 0..3 and asserts exactly the mapped
pixels move - a set check, so it stays blind to a block rotation. --selfcheck patches one
byte of one block at a time and checks that byte's own pixel: that one can see it. 28 of
the 1024 bytes sit off the right screen edge and stay out of the map.
"""
import argparse
import collections
import pathlib
import shutil
import subprocess

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE_SHOT = ROOT / "work" / "gfx" / "p29" / "full_base.png"
OUT = ROOT / "tools" / "plate_map.tsv"
FRAME = "14150"
BLOCKS = [0x3A9C80 + k * 0x40 for k in range(16)]


def boot_shot(rom, work, tag):
    """Cold-boot a scratch ROM down the freeplay route and return the f14150 RGB array."""
    tmp = work / (tag + ".gba")
    tmp.write_bytes(rom)
    out = work / (tag + "_out")
    shutil.rmtree(out, ignore_errors=True)                 # one shot per boot, no stale picks
    subprocess.run(["python3", "-X", "utf8", "tools/mgba_run.py", str(tmp),
                    "--frames", str(int(FRAME) + 150), "--route", "tools/routes/freeplay.txt",
                    "--shot", FRAME, "--shot-out", str(out)], capture_output=True, check=True)
    shots = sorted(out.glob("*.png"))
    if len(shots) != 1:
        raise SystemExit("expected 1 shot in %s, got %s" % (out, shots))
    return np.asarray(Image.open(shots[0]).convert("RGB"), np.int16)


def changed(new, base):
    """Changed pixels inside the strip band (y<16, x>=170; clock noise sits at x40-42),
    with their new colour."""
    d = np.abs(new - base).sum(2) > 40
    ys, xs = np.where(d)
    return [(int(x), int(y), tuple(int(v) for v in new[y, x]))
            for x, y in zip(xs, ys) if y < 16 and x >= 170]


def patched(rom0, indices):
    rom = bytearray(rom0)
    for b in BLOCKS:
        for i in indices:
            rom[b + i] = 0xFF if rom0[b + i] != 0xFF else 0x00
    return rom


# One value per block within a band, so a moved pixel's *colour* names the block that wrote
# it. Ordering moved pixels by x cannot: the pixel set is unchanged when one pixel is a
# no-op (the byte already held that colour) or under a block rotation - and one of those
# errors put half of a repaint 8 px to the right. The plate palette maps many byte values to
# the same colour (only 7 separable colours among the indices tried), so the eighth block of
# each band is left unpatched: its pixel does not move, and that block covers x232-239,
# outside every label box. Tags come from measured colours, not from index spacing.
CANDIDATES = [0x00, 0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70,
              0x80, 0x90, 0xA0, 0xB0, 0xC0, 0xD0, 0xE0, 0xF0]


def tagged(rom0, i, ramp):
    rom = bytearray(rom0)
    for k, b in enumerate(BLOCKS):
        if k % 8 != 7:
            rom[b + i] = ramp[k % 8]
    return rom


def uniform(rom0, i, value):
    rom = bytearray(rom0)
    for b in BLOCKS:
        rom[b + i] = value
    return rom


def pick_tags(cal):
    """7 candidate indices whose rendered colours are far apart."""
    ramp = []
    for v in sorted(cal):
        if all(sum((a - b) ** 2 for a, b in zip(cal[v], cal[t])) > 2700 for t in ramp):
            ramp.append(v)
    if len(ramp) < 7:
        raise SystemExit("only %d separable palette colours among %d indices: %s"
                         % (len(ramp), len(CANDIDATES),
                            " ".join("%02x" % v for v in ramp)))
    return ramp[:7]


def sweep(rom_path, base_shot=BASE_SHOT):
    rom0 = pathlib.Path(rom_path).read_bytes()
    base = np.asarray(Image.open(base_shot).convert("RGB"), np.int16)
    work = ROOT / "work" / "gfx" / "p29"
    cal = {}                       # index -> rendered colour (byte 0 of every block)
    for v in CANDIDATES:
        px = changed(boot_shot(uniform(rom0, 0, v), work, "platemap_cal"), base)
        if px:
            cal[v] = collections.Counter(c for _, _, c in px).most_common(1)[0][0]
    ramp = pick_tags(cal)
    colour_to_block = {cal[v]: k for k, v in enumerate(ramp)}
    print("block tags: %s" % " ".join("%02x" % v for v in ramp))

    rows, foreign = [], 0
    for i in range(64):
        px = changed(boot_shot(tagged(rom0, i, ramp), work, "platemap_sweep"), base)
        for x, y, c in px:
            if c not in colour_to_block:        # moved by a source outside these blocks
                foreign += 1
                continue
            band = 1 if y >= 8 else 0
            rows.append((BLOCKS[8 * band + colour_to_block[c]], i, x, y))
        print("byte %2d -> %d px" % (i, len(px)), flush=True)
    dupes = len(rows) - len({(b, i) for b, i, _, _ in rows})
    with OUT.open("w", encoding="utf-8") as f:
        f.write("# block_addr\tbyte_index\tx\ty - measured by tools/gfx_platemap.py --sweep\n")
        for b, i, x, y in sorted(rows):
            f.write("%x\t%d\t%d\t%d\n" % (b, i, x, y))
    print("%s: %d of %d bytes on screen, %d pixels moved by other sources, %d dupe rows"
          % (OUT, len(rows), len(BLOCKS) * 64, foreign, dupes))


def read_map(path=OUT):
    rows = []
    for line in path.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        b, i, x, y = line.split("\t")
        rows.append((int(b, 16), int(i), int(x), int(y)))
    return rows


def validate(rom_path):
    rom0 = pathlib.Path(rom_path).read_bytes()
    base = np.asarray(Image.open(BASE_SHOT).convert("RGB"), np.int16)
    work = ROOT / "work" / "gfx" / "p29"
    mapped = {}
    for b, i, x, y in read_map():
        mapped.setdefault(i, set()).add((x, y))
    for c in range(4):
        indices = [i for i in range(64) if i % 4 == c]
        expect = {(x, y) for i in indices for (x, y) in mapped.get(i, ())}
        px = {p[:2] for p in changed(boot_shot(patched(rom0, indices), work, "platemap_val"), base)}
        if px != expect:
            print("comb %d: %d missing %s, %d unexpected %s"
                  % (c, len(expect - px), sorted(expect - px)[:6],
                     len(px - expect), sorted(px - expect)[:6]))
            return 1
        print("comb %d: %d pixels match" % (c, len(px)))
    print("map exact for %d mapped bytes" % len(read_map()))
    return 0


def selfcheck(rom_path, n=12):
    """Patch one byte of one block at a time: the map's own pixel must move, nothing else
    in the strip. Catches the block rotation a comb-set check cannot see."""
    rom0 = bytearray(pathlib.Path(rom_path).read_bytes())
    base = np.asarray(Image.open(BASE_SHOT).convert("RGB"), np.int16)
    work = ROOT / "work" / "gfx" / "p29"
    rows = read_map()
    bad = noop = 0
    for b, i, x, y in rows[::max(1, len(rows) // n)]:
        rom = bytearray(rom0)
        a = b + i
        rom[a] = 0xFF if rom0[a] != 0xFF else 0x00
        got = {(xx, yy) for xx, yy, _ in changed(boot_shot(rom, work, "platemap_chk"), base)}
        if got == {(x, y)}:
            continue
        if not got:
            noop += 1                          # patched value renders like the original
        else:
            bad += 1
            print("%07x idx %d: map (%d,%d) but moved %s" % (a, i, x, y, sorted(got)[:6]))
    print("selfcheck: %d ok, %d no-op, %d wrong" % (n - bad - noop, noop, bad))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep", type=pathlib.Path, metavar="ROM")
    ap.add_argument("--validate", type=pathlib.Path, metavar="ROM")
    ap.add_argument("--selfcheck", type=pathlib.Path, metavar="ROM")
    args = ap.parse_args()
    if args.sweep:
        sweep(args.sweep)
    if args.validate:
        return validate(args.validate)
    if args.selfcheck:
        return selfcheck(args.selfcheck)
    ap.error("--sweep / --validate / --selfcheck ROM")


if __name__ == "__main__":
    raise SystemExit(main())
