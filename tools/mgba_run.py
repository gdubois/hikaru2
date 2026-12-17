#!/usr/bin/env python3
"""Run the GBA in mGBA's Python core and dump memory — fast enough for RE tracing.

Mesen's Lua address hooks crawl at ~15 KB of watched range; this core runs a
whole route in ~2 s and lets Python read RAM/ROM directly.

    python3 tools/mgba_run.py ROM --frames 5301 --route tools/routes/options.txt \
        --probe 2000,4700,4900 --dump wram=work/ram.bin --dump vram=work/vram.bin

--route lines are "<frames> <keys>", keys = "-" (none) or "a|b|start|right|...".
`import mgba_env` (the shared package's boot seam) above the bindings preloads
tools/mgba-build/mgba-shim.so (stubs for the eReader symbols libmgba drops when it is built
without PNG); it re-execs the script once.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import sys
from collections.abc import Iterator, Sequence
from typing import NamedTuple

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke, KEYS, plan_of  # noqa: E402  (boot seam + the shared poke/route grammars)
from screenkeys import SCREENKEYS, load_screenkeys, parse_window, save_screenkey  # noqa: E402,F401  (screen table data side)
from mgba import log as _log  # noqa: E402
import mgba.image  # noqa: E402

import mgba.core  # noqa: E402

from PIL import Image

_log.silence()  # the HLE BIOS logs one line per SWI; 8000 lines per run

# DISPCNT, BGCNT0-3, BGxOFS(4), WIN0H, WIN0V, WININ, MOSAIC, BLDCNT, BLDALPHA,
# KEYINPUT (active low)
REGS = [0x00, 0x08, 0x0A, 0x0C, 0x0E, 0x10, 0x12, 0x14, 0x16, 0x18, 0x1A, 0x1C, 0x1E,
        0x40, 0x42, 0x44, 0x4C, 0x50, 0x52, 0x130]


def ppu(core, frame):
    """Print the PPU registers at FRAME (DISPCNT, BGCNTs, windows, blend, keys)."""
    io = core.memory.io.u16
    print(f"f={frame:<5} " + " ".join(f"{r:02X}:{io[r]:04X}" for r in REGS))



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

    def poke32(self, addr: int, val: int) -> None:
        """Little-endian u32 write into EWRAM/IWRAM at the CPU address ADDR."""
        poke(self.core, addr, val)


def region_bytes(core, name: str) -> bytes:
    """Whole region buffer. `vramfull` is the shim's CPU-side `vram` window zero-padded
    to 0x20000. The window base is VRAM 0x400: the 0x400 palette is a separate region
    and is NOT in this dump, so dump index i is VRAM 0x400+i (base corrected pass 132;
    the window covers VRAM 0x400-0x18400 - tiles and both maps at standard offsets
    relative to that base). Pass 130: it used to read mGBA's render-side native image,
    which is stale mid-run (byte-identical across frames) and only synced at run end;
    the CPU-side read is live at every frame and equals the window's real bytes
    exactly."""
    if name == "vramfull":
        region = core.memory.vram
        buf = bytes(bytearray(region.u8[0:region.size]))
        return buf + b"\0" * (0x20000 - len(buf))
    region = getattr(core.memory, name)
    # the shim's u8[0:] stops one short of the region (palette lands 1023 of 0x400), and a
    # truncated palette breaks every tool that reads it as u16 pairs
    return bytes(bytearray(region.u8[0:region.size]))


def window_bytes(core, spec: str) -> bytes:
    """The window's region slices concatenated from the live core."""
    return b"".join(region_bytes(core, r)[o:o + n] for r, o, n in parse_window(spec))


def repin(screen: str, side: str, frame: int, route: str, rom: str,
          window: str | None = None, pokes: Sequence[str] = ()) -> str:
    """Run ROUTE on ROM to FRAME, hash the window there, write it into the table.

    `side` is only the table column (jp/en); the bytes always come from ROM as given.
    Poke specs are applied at their frames, the way the tour applies them: the write
    lands after that frame's render, before the run continues.
    Returns the digest written.
    """
    table = load_screenkeys()
    spec = window or table.get(screen, {}).get("window")
    if not spec:
        raise ValueError("screen %s has no window spec (pass --window)" % screen)
    regions = sorted({r for r, _o, _n in parse_window(spec)})
    poke_at: dict[int, list[tuple[int, int]]] = {}
    for fr, addr, val, _w in parse_pokes(list(pokes)):
        poke_at.setdefault(fr, []).append((addr, val))
    got = None
    plan = plan_of(route)
    idle = frame - sum(span for span, _ in plan)
    if idle > 0:  # the shot may trail the route's last keypress (qa_tour does the same)
        plan.append((idle, "-"))
    run = Session(rom, plan)
    for fr in run.run(sorted(set(poke_at) | {frame}), regions):
        for addr, val in poke_at.get(fr.number, ()):
            run.poke32(addr, val)
        if fr.number == frame:
            got = fr
    if got is None:
        raise RuntimeError("route %s never reached frame %d" % (route, frame))
    blob = b"".join(got.memory[r][o:o + n] for r, o, n in parse_window(spec))
    digest = hashlib.sha1(blob).hexdigest()
    save_screenkey(screen, side, digest, window=window)
    print("repin %s %s f=%d window=%s sha1=%s" % (screen, side, frame, spec, digest))
    return digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--route")
    ap.add_argument("--probe", help="comma list of frames at which to print PPU regs")
    ap.add_argument("--find", help="stop when ROM bytes OFF:LEN (default 64) appear in VRAM")
    ap.add_argument("--dump", action="append", default=[],
                    help="REGION[:start:len]=out.bin (wram/iwram/vram/vramfull/palette/"
                    "oam/rom; vramfull = 0x20000 bytes, CPU-side VRAM zero-padded)")
    ap.add_argument("--shot", help="comma list of frames or screen names; a name resolves "
                                   "through the screen table: the first frame whose window "
                                   "hash matches is shot as NAME_fNNNNNN.png")
    ap.add_argument("--repin", help="screen name: hash its window at --repin-frame and write "
                                    "that side's hash into the screen table")
    ap.add_argument("--side", choices=("jp", "en"), help="table column for --repin")
    ap.add_argument("--repin-frame", type=int, help="frame at which --repin hashes the window")
    ap.add_argument("--window", help="window spec region:off:len,... for --repin")
    ap.add_argument("--shot-out", default="work/qa/mgba")
    ap.add_argument("--winhash", type=int,
                    help="debug: print the window digest (from --window) at this frame")
    ap.add_argument("--poke", action="append", default=[],
                    help="FRAME:ADDR:VAL write a u32 into EWRAM/IWRAM at that frame")
    ap.add_argument("--findram", action="append", default=[],
                    help="FRAME:VAL print EWRAM/IWRAM addresses holding that u32")
    ap.add_argument("--ramdump", action="append", default=[],
                    help="FRAME:REGION=out.bin write a RAM region at that frame")
    ap.add_argument("--sav", help="SRAM save file: loaded before the run, written back after "
                                  "(OVERWRITES the file in place - copy it first if you need the pre-run bytes)")
    ap.add_argument("--state", help="raw state file (from --save-state): warp into it at f=0")
    ap.add_argument("--save-state", help="write the raw state stream at the end of the run")
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    # the reset below lands after the video-buffer decision so a shot run binds then
    # resets exactly like Session.run does (pass 133)

    sig = None
    if a.find:
        parts = [int(x, 0) for x in a.find.split(":")]
        rom = open(a.rom, "rb").read()
        off = parts[0]
        while not any(rom[off:off + 32]):
            off += 1
        sig = rom[off:off + (parts[1] if len(parts) > 1 else 64)]

    if a.repin:
        if a.repin_frame is None or not a.route or not a.side:
            sys.exit("--repin needs --route, --repin-frame and --side")
        repin(a.repin, a.side, a.repin_frame, a.route, a.rom, a.window, a.poke)
        return 0

    plan = plan_of(a.route) if a.route else []
    probes = {int(x, 0) for x in a.probe.split(",")} if a.probe else set()
    shots, names = set(), []
    for tok in (a.shot.split(",") if a.shot else []):
        try:
            shots.add(int(tok, 0))
        except ValueError:
            names.append(tok)
    table = load_screenkeys()
    pending: dict[str, dict] = {}
    for n in names:
        if n not in table:
            sys.exit("screen %s is not in the screen table %s" % (n, SCREENKEYS))
        pending[n] = {"window": table[n]["window"],
                      "digests": {h for h in table[n]["hashes"].values() if h}}
    fb = None
    if shots or names:
        fb = mgba.image.Image(*core.desired_video_dimensions())
        core.set_video_buffer(fb)
    core.reset()  # the software renderer is bound to the core at reset
    if a.sav and os.path.exists(a.sav):
        # cold runs start with blank SRAM, so rank points/wins reset every run;
        # this carries them over so a rank-up can be reached without a real session
        sram = core.memory.sram
        for i, b in enumerate(open(a.sav, "rb").read()):
            sram.u8[i] = b
        print("loaded %s into SRAM (%d bytes)" % (a.sav, i + 1))
    if shots or names:
        os.makedirs(a.shot_out, exist_ok=True)
    print("title:", core.game_title, "| logo word:",
          "%08X" % core.memory.rom.u32[0xC0])


    if a.state:
        if not core.load_raw_state(open(a.state, "rb").read()):
            sys.exit(f"{a.state} is not an mGBA state for this ROM")
        print("loaded state %s (frames count from here)" % a.state)
    pokes, finds = {}, {}
    for fr, addr, val, w in parse_pokes(a.poke):
        pokes.setdefault(fr, []).append((addr, val, w))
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
            for addr, val, w in pokes[frame]:
                poke(core, addr, val, w)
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
        if a.winhash and frame == a.winhash and a.window:
            print("winhash f=%d %s" % (frame, hashlib.sha1(window_bytes(core, a.window)).hexdigest()))
        for name in list(pending):
            entry = pending[name]
            if hashlib.sha1(window_bytes(core, entry["window"])).hexdigest() in entry["digests"]:
                del pending[name]
                tag = "".join(c if c.isalnum() else "_" for c in name)
                p = os.path.join(a.shot_out, "%s_f%06d.png" % (tag, frame))
                fb.to_pil().convert("RGB").save(p)
                print("shot %s f=%d -> %s" % (name, frame, p))
        if sig:
            # one source for the CPU-side window read: region_bytes("vram") is
            # byte-identical to the old inline read (no zero-pad boundary artifact)
            if sig in region_bytes(core, "vram"):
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
    if pending:
        sys.exit("screenkeys never held over %d frames: %s" % (frame, sorted(pending)))
    if a.save_state:
        os.makedirs(os.path.dirname(a.save_state) or ".", exist_ok=True)
        open(a.save_state, "wb").write(bytes(core.save_raw_state()))
        print("wrote state -> %s" % a.save_state)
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
