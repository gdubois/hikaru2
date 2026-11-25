#!/usr/bin/env python3
"""Run the GBA in mGBA's Python core and dump memory — fast enough for RE tracing.

Mesen's Lua address hooks crawl at ~15 KB of watched range; this core runs a
whole route in ~2 s and lets Python read RAM/ROM directly.

    python3 tools/mgba_run.py ROM --frames 5301 --route tools/routes/options.txt \
        --probe 2000,4700,4900 --dump wram=work/ram.bin --dump vram=work/vram.bin

--route lines are "<frames> <keys>", keys = "-" (none) or "a|b|start|right|...".
`import mgba_env` above the bindings preloads tools/mgba-build/mgba-shim.so (stubs for the
eReader symbols libmgba drops when it is built without PNG); the import re-execs the script once.
"""
from __future__ import annotations
import argparse
import glob
import os
import sys
from collections.abc import Iterator, Sequence
from typing import NamedTuple

TOOLS = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(TOOLS, "mgba-build")
for _p in glob.glob(os.path.join(BUILD, "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
from mgba import log as _log  # noqa: E402
import mgba.image  # noqa: E402

import mgba.core  # noqa: E402

from PIL import Image

_log.silence()  # the HLE BIOS logs one line per SWI; 8000 lines per run
from mgba._pylib import ffi  # noqa: E402
KEYS = {
    "a": "KEY_A", "b": "KEY_B", "select": "KEY_SELECT", "start": "KEY_START",
    "right": "KEY_RIGHT", "left": "KEY_LEFT", "up": "KEY_UP", "down": "KEY_DOWN",
    "l": "KEY_L", "r": "KEY_R",
}

# DISPCNT, BGCNT0-3, BGxOFS(4), WIN0H, WIN0V, WININ, MOSAIC, BLDCNT, BLDALPHA,
# KEYINPUT (active low)
REGS = [0x00, 0x08, 0x0A, 0x0C, 0x0E, 0x10, 0x12, 0x14, 0x16, 0x18, 0x1A, 0x1C, 0x1E,
        0x40, 0x42, 0x44, 0x4C, 0x50, 0x52, 0x130]


def ppu(core, frame):
    """Print the PPU registers at FRAME (DISPCNT, BGCNTs, windows, blend, keys)."""
    io = core.memory.io.u16
    print(f"f={frame:<5} " + " ".join(f"{r:02X}:{io[r]:04X}" for r in REGS))


def plan_of(path):
    """Route lines "<frames> <keys>" -> [(span, keys)]."""
    out = []
    for line in open(path):
        parts = line.split()
        if len(parts) >= 2 and not line.startswith("#"):
            out.append((int(parts[0]), parts[1]))
    return out


class Frame(NamedTuple):
    """One captured frame: the screenshot plus the memory read with it."""

    number: int
    image: Image.Image
    memory: dict[str, bytes]


class Session:
    """One cold boot of a ROM, driven by a key route, screenshotted on demand.

    Cold boot is the reliable view for ROM-edit experiments: the game stages code and
    art into RAM at boot, so a save-state run can hide gfx edits (docs/re/graphics.md).
    Save states are the other direction: STATE warps straight into a mid-game screen no
    key route reaches (save_states/*.ss0), and frames then count from the state load.
    """

    def __init__(self, rom: str, plan: Sequence[tuple[int, str]],
                 state: str | None = None) -> None:
        """Load ROM with route PLAN; STATE is an mGBA .ss0 to warp into, if given.

        Raises:
            RuntimeError: if mGBA cannot load the ROM.
        """
        self.core = mgba.core.load_path(rom)
        if self.core is None:
            raise RuntimeError(f"mGBA could not load {rom}")
        self.plan = list(plan)
        self.state = state

    def run(self, shots: Sequence[int], regions: Sequence[str] = (),
            stop: int | None = None) -> Iterator[Frame]:
        """Yield each frame in SHOTS after PLAN, with whole REGIONS read alongside.

        Args:
            shots: frame numbers to screenshot, counted from the boot or state load.
            regions: mGBA memory region names (vram, palette, oam, wram, iwram).
            stop: cap on frames run; the route's own spans bound the run if None.

        Yields:
            Frame for every requested shot, in increasing frame order.
        """
        left = sorted(set(shots))
        fb = mgba.image.Image(*self.core.desired_video_dimensions())
        self.core.set_video_buffer(fb)
        self.core.reset()  # the software renderer binds to the core at reset
        if self.state:
            with open(self.state, "rb") as handle:
                if not self.core.load_raw_state(handle.read()):
                    raise RuntimeError(f"{self.state} is not an mGBA state for this ROM")
        frame = 0
        for span, keys in self.plan:
            mask = self.mask(keys)
            for _ in range(span):
                if stop is not None and frame >= stop:
                    return
                self.core.set_keys(raw=mask)
                self.core.run_frame()
                frame += 1
                if frame in left:
                    left.remove(frame)
                    yield Frame(frame, fb.to_pil().convert("RGB"), self.memory(regions))
                    if not left:
                        return
            self.core.set_keys(raw=0)

    def memory(self, regions: Sequence[str]) -> dict[str, bytes]:
        """Read whole memory regions by name (vram, palette, oam, wram, iwram, vramfull)."""
        return {name: region_bytes(self.core, name) for name in regions}

    def save_state(self, path: str) -> None:
        """Write the current core state; Session(..., state=PATH) warps back into it.

        States freeze RAM, not the ROM: regenerate them after any code, font or gfx
        edit, or they replay the old build's memory against the new ROM.
        """
        state = self.core.save_raw_state()
        if state is None:
            raise RuntimeError("mGBA could not save a state for this core")
        with open(path, "wb") as handle:
            handle.write(bytes(state))

    def mask(self, keys: str) -> int:
        """Route key names ("a|start") -> mGBA key bitmask ("-" and unknown = none)."""
        mask = 0
        for key in keys.split("|"):
            if key in KEYS:
                mask |= 1 << getattr(self.core, KEYS[key])  # KEY_* are bit indices
        return mask


def region_bytes(core, name: str) -> bytes:
    """Whole region buffer. `vramfull` is mGBA's 0x20000-byte VRAM image: the GBA's BG
    screen maps live at 0x1C000+ in it and `core.memory.vram` (0x18000) misses them."""
    if name == "vramfull":
        return bytes(bytearray(ffi.buffer(core._native.video.vram, 0x20000)))
    region = getattr(core.memory, name)
    # the shim's u8[0:] stops one short of the region (palette lands 1023 of 0x400), and a
    # truncated palette breaks every tool that reads it as u16 pairs
    return bytes(bytearray(region.u8[0:region.size]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--route")
    ap.add_argument("--probe", help="comma list of frames at which to print PPU regs")
    ap.add_argument("--find", help="stop when ROM bytes OFF:LEN (default 64) appear in VRAM")
    ap.add_argument("--dump", action="append", default=[],
                    help="REGION[:start:len]=out.bin (wram/iwram/vram/vramfull/palette/"
                    "oam/rom; vramfull = 0x20000 bytes with the BG maps at 0x18000+)")
    ap.add_argument("--shot", help="comma list of frames at which to write a PNG")
    ap.add_argument("--shot-out", default="work/qa/mgba")
    ap.add_argument("--poke", action="append", default=[],
                    help="FRAME:ADDR:VAL write a u32 into EWRAM/IWRAM at that frame")
    ap.add_argument("--findram", action="append", default=[],
                    help="FRAME:VAL print EWRAM/IWRAM addresses holding that u32")
    ap.add_argument("--ramdump", action="append", default=[],
                    help="FRAME:REGION=out.bin write a RAM region at that frame")
    ap.add_argument("--sav", help="SRAM save file: loaded before the run, written back after")
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    core.reset()
    if a.sav and os.path.exists(a.sav):
        # cold runs start with blank SRAM, so rank points/wins reset every run;
        # this carries them over so a rank-up can be reached without a real session
        sram = core.memory.sram
        for i, b in enumerate(open(a.sav, "rb").read()):
            sram.u8[i] = b
        print("loaded %s into SRAM (%d bytes)" % (a.sav, i + 1))
    print("title:", core.game_title, "| logo word:",
          "%08X" % core.memory.rom.u32[0xC0])

    sig = None
    if a.find:
        parts = [int(x, 0) for x in a.find.split(":")]
        rom = open(a.rom, "rb").read()
        off = parts[0]
        while not any(rom[off:off + 32]):
            off += 1
        sig = rom[off:off + (parts[1] if len(parts) > 1 else 64)]
    vbuf = ffi.buffer(core._native.video.vram, 0x18000)

    plan = plan_of(a.route) if a.route else []
    probes = {int(x, 0) for x in a.probe.split(",")} if a.probe else set()
    shots = {int(x, 0) for x in a.shot.split(",")} if a.shot else set()
    fb = None
    if shots:
        fb = mgba.image.Image(*core.desired_video_dimensions())
        core.set_video_buffer(fb)
        core.reset()  # the software renderer is bound to the core at reset
        os.makedirs(a.shot_out, exist_ok=True)

    def ram_region(addr):
        """(memory region, offset) for an EWRAM/IWRAM address, else None."""
        for base, name, size in ((0x02000000, "wram", 0x40000), (0x03000000, "iwram", 0x8000)):
            if base <= addr < base + size:
                return getattr(core.memory, name), addr - base
        return None

    pokes, finds = {}, {}
    for spec in a.poke:
        fr, addr, val = (int(x, 0) for x in spec.split(":"))
        pokes.setdefault(fr, []).append((addr, val & 0xFFFFFFFF))
    for spec in a.findram:
        fr, val = (int(x, 0) for x in spec.split(":"))
        finds.setdefault(fr, []).append(val & 0xFFFFFFFF)
    dumps = {}
    for spec in a.ramdump:
        fr, rest = spec.split(":", 1)
        region, out = rest.split("=", 1)
        dumps.setdefault(int(fr, 0), []).append((region, out))


    frame, hit = 0, None

    def step(mask):
        nonlocal frame, hit
        core.set_keys(raw=mask)
        core.run_frame()
        frame += 1
        if frame in pokes:
            for addr, val in pokes[frame]:
                region = ram_region(addr)
                if region:
                    mem, off = region
                    for b in range(4):
                        mem.u8[off + b] = val >> (8 * b) & 0xFF
        if frame in finds:
            for val in finds[frame]:
                for base, name in ((0x02000000, "wram"), (0x03000000, "iwram")):
                    buf = region_bytes(core, name)
                    at = [base + i for i in range(0, len(buf) - 3, 4)
                          if int.from_bytes(buf[i:i + 4], "little") == val]
                    print(f"f={frame} RAM {val:#x} in {name}: "
                          + " ".join(f"{x:08X}" for x in at[:24])
                          + (f" (+{len(at) - 24} more)" if len(at) > 24 else ""))
        if frame in dumps:
            for region, out in dumps[frame]:
                os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
                open(out, "wb").write(region_bytes(core, region))
                print("ramdump f=%d %s -> %s" % (frame, region, out))
        if frame in probes:
            ppu(core, frame)
        if frame in shots:
            tag = "".join(c if c.isalnum() else "_" for c in os.path.basename(a.rom))
            p = os.path.join(a.shot_out, "%s_f%06d.png" % (tag, frame))
            fb.to_pil().convert("RGB").save(p)
            print("shot f=%d -> %s" % (frame, p))
        if sig and sig in vbuf[:]:
            hit = frame

    for span, key in plan:
        if frame >= a.frames or hit:
            break
        mask = 0
        for k in key.split("|"):
            if k in KEYS:
                # mGBA's KEY_* are bit indices, not masks: shift before OR-ing
                mask |= 1 << getattr(core, KEYS[k])
        span = min(span, a.frames - frame)
        for _ in range(span):
            step(mask)
        core.set_keys(raw=0)
    while frame < a.frames and not hit:
        step(0)
    print("ran", frame, "frames", ("| VRAM signature hit at f=%d" % hit) if hit else "| no signature hit")
    if a.sav:
        os.makedirs(os.path.dirname(a.sav) or ".", exist_ok=True)
        open(a.sav, "wb").write(region_bytes(core, "sram"))
        print("wrote SRAM -> %s" % a.sav)

    for spec in a.dump:
        where, out = spec.split("=")
        parts = where.split(":")
        buf = region_bytes(core, parts[0])
        start = int(parts[1], 0) if len(parts) > 1 else 0
        size = int(parts[2], 0) if len(parts) > 2 else len(buf) - start
        data = buf[start:start + size]
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        open(out, "wb").write(data)
        print("dumped %s (%d bytes) -> %s" % (where, size, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
