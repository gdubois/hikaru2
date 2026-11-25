-- Log every write to the PPU/DMA I/O range for frames [DUMP_AT-IOWIN, DUMP_AT], with the
-- scanline and PC. The options screen reconfigures the PPU mid-frame, so the end-of-frame
-- register dump hides which tiles/maps each line uses; this recovers the real per-line setup.
--   emu.py ROM --route R --shots 5300 --script tools/lua/dev/iowrite.lua --var DUMP_AT=5300
local at = DUMP_AT or (FRAMES and FRAMES - 1)
assert(at, "set --frames or --var DUMP_AT=N")
local win = tonumber(IOWIN or 1)
local lo = tonumber(IOW_LO or "0x04000000")
local hi = tonumber(IOW_HI or "0x040000E0")
local frame = 0
L.on_frame(function(fr) frame = fr end)


local function rd16(a)
  local v = emu.read(a, emu.memType.gbaMemory)
  if v < 0 then v = v + 65536 end
  return v % 65536
end

L.on_write(lo, hi, L.safe(function(a, v)
  if frame < at - win or frame > at then return end
  L.log(string.format("f=%d vc=%3d w %08X = %04X pc=%08X", frame, rd16(0x04000006), a, v, L.pc()))
end))
