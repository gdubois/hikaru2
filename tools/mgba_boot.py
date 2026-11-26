#!/usr/bin/env python3
"""The one boot seam for the mGBA python core: sys.path + the LD_PRELOAD re-exec, and the
poke grammar/writer every probe shares. Call `ensure_env()` before importing capstone or
any `mgba` binding.

libmgba in tools/mgba-build is built without PNG, so it drops the eReader symbols; without
tools/mgba-build/mgba-shim.so preloaded, `import mgba` dies on
`undefined symbol: EReaderScanLoadImage`. LD_PRELOAD is read at exec, so set it and re-exec once
(the second pass sees the shim already listed and imports normally). Windows clones have no .so to
preload, so it is a no-op there.
"""
import glob
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
SHIM = os.path.join(TOOLS, "mgba-build", "mgba-shim.so")


def ensure_env() -> None:
    """Put the vendored mGBA build on sys.path; re-exec once with mgba-shim.so preloaded."""
    for _p in glob.glob(os.path.join(TOOLS, "mgba-build", "python", "lib.*")):
        sys.path.insert(0, _p)
    sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
    sys.path.insert(0, TOOLS)
    if os.path.exists(SHIM) and "mgba-shim.so" not in os.environ.get("LD_PRELOAD", ""):
        os.environ["LD_PRELOAD"] = (os.environ.get("LD_PRELOAD", "") + ":" + SHIM).lstrip(":")
        os.execv(sys.executable, [sys.executable] + sys.argv)


def parse_pokes(specs):
    """--poke specs "FRAME:ADDR:VAL[:WIDTH]" -> [(frame, addr, val, width)].

    Fields parse base-0 (0x hex or decimal); WIDTH is the byte width, default 4 (u32),
    the extension ramwp/mgba_bp/vramtilewatch document. val is masked to 32 bits.
    Negative fields raise: a negative frame never fires (it silently no-op'd), and a
    negative addr/val was always nonsense.
    """
    out = []
    for s in specs:
        parts = s.split(":")
        if len(parts) not in (3, 4):
            raise ValueError(f'--poke wants "FRAME:ADDR:VAL[:WIDTH]", got {s!r}')
        nums = [int(x, 0) for x in parts]
        if any(n < 0 for n in nums):
            raise ValueError(f"--poke fields must be non-negative, got {s!r}")
        out.append((nums[0], nums[1], nums[2] & 0xFFFFFFFF,
                    nums[3] if len(parts) == 4 else 4))
    return out


def poke(core, addr, val, width=4):
    """Little-endian `width`-byte write into EWRAM/IWRAM at the CPU address ADDR."""
    if 0x03000000 <= addr < 0x03008000:
        mem, off = core.memory.iwram, addr - 0x03000000
    else:
        mem, off = core.memory.wram, addr - 0x02000000
    for b in range(width):
        mem.u8[off + b] = val >> (8 * b) & 0xFF
