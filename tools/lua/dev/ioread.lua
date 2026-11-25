-- Print the GBA display registers at frame DUMP_AT straight from the core, to check what
-- ppudump's io.bin mirror actually contains.
--   emu.py ROM --state-in S --frames N --script tools/lua/dev/ioread.lua --var DUMP_AT=1550
local at = DUMP_AT or (FRAMES and FRAMES - 1)
assert(at, "set --frames or --var DUMP_AT=N")
local regs = {
  DISPCNT = 0x00, DISPSTAT = 0x04, VCNT = 0x06,
  BG0CNT = 0x08, BG1CNT = 0x0A, BG2CNT = 0x0C, BG3CNT = 0x0E,
  BG0HOFS = 0x10, BG0VOFS = 0x12, BG1HOFS = 0x14, BG1VOFS = 0x16,
  BG2HOFS = 0x18, BG2VOFS = 0x1A, BG3HOFS = 0x1C, BG3VOFS = 0x1E,
  WIN0H = 0x48, WIN0V = 0x4A, WININ = 0x4C, BLDCNT = 0x50, MOSAIC = 0x40,
}
local done = false
L.on_frame(function(fr)
  if fr ~= at or done then return end
  done = true
  for k, o in pairs(regs) do
    local v = emu.read(0x04000000 + o, emu.memType.gbaMemory)
    if v < 0 then v = v + 65536 end
    L.log(string.format("%-8s = %04X", k, v))
  end
  L.log(string.format("io mirror bytes 0x00-0x1F: %s",
    table.concat((function() local t = {}
      for i = 0, 0x1F do local b = emu.read(0x04000000 + i, emu.memType.gbaMemory)
        if b < 0 then b = b + 256 end t[#t + 1] = string.format("%02X", b) end
      return t end)(), " ")))
end)
