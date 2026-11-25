#!/usr/bin/env python3
"""Phase 6 label-chrome probe tool: decode-preview a ROM/VRAM byte range, and
patch a scratch ROM + cold-boot to the options screen + report which screen
pixels the patch moved (the only reliable channel, since this game reconfigures
the PPU mid-frame so register/palette snapshots never match the rendered frame).

  python3 tools/mesen_qa.py render ROM_OR_BIN LO HI --out PNG [--fmt FMT] [--pal PALBIN] [--bank N]
  python3 tools/mesen_qa.py probe --patches "LO-HI[:MODE],..." --name p1 [--rom BUILD] [--shot 5300]

FMT: gba4 (planar 4bpp 8x8), chunky4 (4 B/row, low nibble = left), bpp8x8, bpp8x16 (16 B/row),
     bpp16 (16x16 blocks, 16 B/row), map16 (16x16 as 4 8x8 tiles, per GBA order)
MODES for probe: zero | 88 | ramp | bN (per-32-byte block: 0xFF if bit N of block index else 0x00) |
cN (per byte: 0xFF if bit N of byte index within block else 0x00) | xHH (constant byte HH)
"""
import argparse, glob, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build", "Hikaru no Go (English).gba")
EMU = os.path.join(ROOT, ".agents", "skills", "translate-retro-game", "scripts", "emu.py")
ROUTE = os.environ.get("P6_ROUTE") or os.path.join(ROOT, "work", "route_opt.txt")
# unique: two probes may run at once
SCRATCH = os.path.join(ROOT, "work", "p6b-%d.gba" % os.getpid())
QA = os.path.join(ROOT, "work", "qa", "p6b")

# three JP option labels, boxes x,y,w,h in screen pixels (measured from work/qa/opt2/f005300.png)
LABELS = [("name", 54, 6, 92, 30), ("backup", 54, 42, 152, 28), ("quit", 54, 78, 92, 28)]


def ink_mask(img):
    """white/cyan label ink in the three label boxes (used as the 'is the label still
    drawn' detector; background corruption does not move these pixels)."""
    r, g, b = (img[..., i].astype(int) for i in range(3))
    m = ((r > 190) & (g > 190) & (b > 190)) | ((b > 150) & (g > 150) & (r < 140))
    keep = np.zeros(m.shape, bool)
    for _, x, y, w, h in LABELS:
        keep[y:y + h, x:x + w] = True
    return m & keep


def tile_pixels(blk, fmt):
    """decode one tile block -> (h, w) numpy index array"""
    if fmt == "gba4":                      # planar 4bpp, 8x8, 32 B
        out = np.zeros((8, 8), np.uint8)
        for py in range(8):
            for b in range(4):
                byte = blk[py * 4 + b]
                for x in range(8):
                    out[py, x] |= ((byte >> x) & 1) << b
        return out
    if fmt == "gba8":                      # planar 8bpp, 8x8, 64 B
        out = np.zeros((8, 8), np.uint8)
        for py in range(8):
            for b in range(8):
                byte = blk[py * 8 + b]
                for x in range(8):
                    out[py, x] |= ((byte >> x) & 1) << b
        return out
    if fmt == "chunky4":                   # 4 B/row, low nibble = left pixel
        h = len(blk) // 4
        out = np.zeros((h, 8), np.uint8)
        for py in range(h):
            for x in range(4):
                out[py, 2 * x] = blk[py * 4 + x] & 15
                out[py, 2 * x + 1] = blk[py * 4 + x] >> 4
        return out
    if fmt in ("bpp8x8", "bpp8x16", "bpp16"):
        w = {"bpp8x8": 8, "bpp8x16": 16, "bpp16": 16}[fmt]
        h = len(blk) // w
        return np.frombuffer(blk, np.uint8).reshape(h, w)
    if fmt == "map16":                     # 16x16 4bpp planar, GBA tile order, 128 B
        out = np.zeros((16, 16), np.uint8)
        for i in range(4):
            sub = tile_pixels(blk[i * 32:(i + 1) * 32], "gba4")
            out[(i // 2) * 8:(i // 2) * 8 + 8, (i % 2) * 8:(i % 2) * 8 + 8] = sub
        return out
    if fmt == "interleave16":              # 16 px/row 8bpp, tile pairs interleaved per row
        h = len(blk) // 16
        out = np.zeros((h * 2, 16), np.uint8)
        b = np.frombuffer(blk, np.uint8).reshape(h, 16)
        out[0::2] = b
        return out
    raise SystemExit("unknown fmt " + fmt)


TILESIZE = {"gba4": 32, "gba8": 64, "chunky4": None, "bpp8x8": 64, "bpp8x16": None,
            "bpp16": 256, "map16": 128, "interleave16": None}
CHUNK = {"chunky4": 4, "bpp8x16": 16, "interleave16": 16}


def render(data, fmt, cols=16, pal=None, bank=0, div=1, scale=6):
    if fmt in CHUNK:
        ch = CHUNK[fmt]
        tiles = [data[i:i + ch * 8] for i in range(0, len(data) - ch * 8 + 1, ch * 8)]
        tilew = ch * 2 if fmt == "chunky4" else ch
    else:
        ts = TILESIZE[fmt]
        tiles = [data[i:i + ts] for i in range(0, len(data) - ts + 1, ts)]
        tilew = 8
    imgs = []
    for t in tiles:
        if len(t) < (CHUNK.get(fmt, TILESIZE[fmt])):
            continue
        px = tile_pixels(t, fmt)
        if pal is not None:
            base = bank * (16 if fmt.endswith("4") else 256)
            rgb = pal[(px.astype(int) + base) % len(pal)]
        else:
            rgb = np.stack([px] * 3, -1)
        imgs.append(rgb)
    if not imgs:
        raise SystemExit("no tiles")
    h = max(i.shape[0] for i in imgs)
    w = max(i.shape[1] for i in imgs)
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.full((rows * (h + 1), cols * (w + 1), 3), 255, np.uint8)
    for k, im in enumerate(imgs):
        r, c = divmod(k, cols)
        sheet[r * (h + 1):r * (h + 1) + h, c * (w + 1):c * (w + 1) + w] = im[:h, :w]
    if scale > 1:
        sheet = np.repeat(np.repeat(sheet, scale, 0), scale, 1)
    return Image.fromarray(sheet)


def palbin(path):
    import struct
    raw = open(path, "rb").read()
    c = np.array(struct.unpack("<%dH" % (len(raw) // 2), raw), np.uint16)
    return np.stack([(c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8], -1).astype(np.uint8)


def find_shot(d, shot):
    hits = sorted(glob.glob(os.path.join(d, "f*[0-9].png")))
    want = [p for p in hits if int(os.path.basename(p)[1:-4]) == shot]
    return want[-1] if want else (hits[-1] if hits else None)


def emu_run(rom, outdir, shot):
    env = dict(os.environ, DOTNET_ROOT=os.path.join(ROOT, "tools", "dotnet"),
               MESEN=os.path.join(ROOT, "tools", "mesen"))
    cmd = [sys.executable, EMU, rom, "--out", outdir, "--route", ROUTE,
           "--frames", str(shot + 300), "--shots", str(shot)]
    subprocess.run(cmd, check=True, env=env, cwd=ROOT)
    return find_shot(outdir, shot)


def base_shot(shot):
    d = os.path.join(QA, "base-" + os.path.basename(ROUTE))
    p = find_shot(d, shot)
    if p is None:
        os.makedirs(d, exist_ok=True)
        p = emu_run(BUILD, d, shot)
    return p


def parse_patches(spec):
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        rng, _, mode = part.partition(":")
        lo, _, hi = rng.partition("-")
        out.append((int(lo, 0), int(hi, 0), mode or "zero"))
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("src"); r.add_argument("lo"); r.add_argument("hi")
    r.add_argument("--fmt", default="gba4"); r.add_argument("--out", required=True)
    r.add_argument("--pal"); r.add_argument("--bank", type=int, default=0)
    r.add_argument("--cols", type=int, default=16); r.add_argument("--scale", type=int, default=6)
    p = sub.add_parser("probe")
    p.add_argument("--patches", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--rom", default=BUILD)
    p.add_argument("--shot", type=int, default=5300)
    a = ap.parse_args()

    if a.cmd == "render":
        data = open(a.src, "rb").read()
        lo, hi = int(a.lo, 0), int(a.hi, 0)
        pal = palbin(a.pal) if a.pal else None
        render(data[lo:hi], a.fmt, a.cols, pal, a.bank, scale=a.scale).save(a.out)
        print(a.out)
        return

    rom = bytearray(open(a.rom, "rb").read())
    for lo, hi, mode in parse_patches(a.patches):
        if mode in ("zero", "88"):
            rom[lo:hi] = bytes([int(mode, 16) if mode != "zero" else 0]) * (hi - lo)
        elif mode.startswith("b"):      # block-index bit N -> whole-block fill
            j = int(mode[1:])
            rom[lo:hi] = b"".join(b"\xff" * 32 if (k >> j) & 1 else b"\x00" * 32
                                  for k in range((hi - lo) // 32))
        elif mode.startswith("z"):      # like b, but only bit-set blocks are zeroed
            j = int(mode[1:])
            for k in range((hi - lo) // 32):
                if (k >> j) & 1:
                    rom[lo + k * 32:lo + k * 32 + 32] = bytes(32)
        elif mode.startswith("d"):      # like c, but only bit-set bytes are zeroed
            j = int(mode[1:])
            for i in range(hi - lo):
                if (i >> j) & 1:
                    rom[lo + i] = 0
        elif mode.startswith("x"):
            rom[lo:hi] = bytes([int(mode[1:], 16)]) * (hi - lo)
        else:
            rom[lo:hi] = bytes(np.arange(lo, hi) * 7 & 0xFF)
    os.makedirs(QA, exist_ok=True)
    scratch = os.path.join(ROOT, "work", "p6b-%s.gba" % a.name)
    open(scratch, "wb").write(rom)
    outdir = os.path.join(QA, a.name)
    shot = a.shot
    got = emu_run(scratch, outdir, shot)
    base = np.array(Image.open(base_shot(shot)).convert("RGB"))
    new = np.array(Image.open(got).convert("RGB"))
    ink = ink_mask(base)
    newink = ink_mask(new)
    ch = np.any(base != new, axis=2)
    print(f"patch {a.patches}")
    print(f"total changed {ch.sum()}, label-ink changed {int((ch & ink).sum())} of {int(ink.sum())}")
    for nm, x, y, w, h in LABELS:
        sub_ink = ink[y:y + h, x:x + w]
        print(f"  {nm:7s} ink {int(sub_ink.sum()):4d} -> changed {int((ch[y:y+h, x:x+w] & sub_ink).sum()):4d}"
              f"   still-present ink {int(newink[y:y+h, x:x+w].sum()):4d}")
    d = os.path.join(QA, a.name)
    np.save(os.path.join(d, "changed.npy"), ch)
    both = np.concatenate([base, new], 1)
    Image.fromarray(both).resize((480 * 2, 320), Image.NEAREST).save(os.path.join(d, "cmp_base_patch.png"))


if __name__ == "__main__":
    main()
