# run 9 scratch: is .u8 stable across accesses? read same offsets via two paths
import sys
sys.path.insert(0, "tools/shared/tools")
from mgba_env import ensure_env
ensure_env()
import mgba.core

core = mgba.core.load_path("rom/Hikaru no Go 2 (Japan).gba")
core.reset()
for _ in range(600):
    core.run_frame()
iw1 = core.memory.iwram
iw2 = core.memory.iwram
for off in (0x7DAC, 0x7DB4, 0x100):
    a = [iw1.u8[off + i] for i in range(4)]
    b = [iw2.u8[off + i] for i in range(4)]
    c = [core.memory.iwram.u8[off + i] for i in range(4)]
    print(hex(off), [hex(v) for v in a], [hex(v) for v in b], [hex(v) for v in c])
# write a marker through u8, read back through a fresh object
core.memory.iwram.u8[0x7F00] = 0xAB
print("marker", hex(core.memory.iwram.u8[0x7F00]), hex(iw1.u8[0x7F00]), hex(iw2.u8[0x7F00]))