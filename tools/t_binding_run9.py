# run 9 scratch: verify mGBA memory-region binding read widths (iwram u8 vs u32)
import sys
sys.path.insert(0, "tools/shared/tools")
from mgba_env import ensure_env
ensure_env()
import mgba.core
import struct

core = mgba.core.load_path("rom/Hikaru no Go 2 (Japan).gba")
core.reset()
for _ in range(5):
    core.run_frame()
m = core.memory
iw = m.iwram
print("type", type(iw))
print("u8[0x100:0x110]", [hex(b) for b in iw.u8[0x100:0x110]])
print("u32[0x40:0x44]", [hex(v) for v in iw.u32[0x40:0x44]])
print("u8 packed     ", [hex(v) for v in struct.unpack("<4I", bytes(iw.u8[0x100:0x110]))])
print("u16[0x80:0x84]", [hex(v) for v in iw.u16[0x80:0x84]])
w = m.wram
print("wram u8[0x29AE:0x29B6]", [hex(b) for b in w.u8[0x29AE:0x29B6]])
print("wram u32[0xA6B:0xA6F]", [hex(v) for v in w.u32[0xA6B // 4:0xA6F // 4]])