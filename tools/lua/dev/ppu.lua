-- Dump display registers, PLTT and the low 8 KB of VRAM (tile maps) at frame
-- DUMP_AT, so offline tools can resolve atlas tiles -> screen cells and colours.
--   emu.py ROM --route R --frames N --script tools/lua/dev/ppu.lua --var DUMP_AT=5300
local at = DUMP_AT or (FRAMES and FRAMES - 1)
assert(at, "set --frames or --var DUMP_AT=N")
local done = false
local function rd(a)
  local v = emu.read(a, emu.memType.gbaMemory)
  if v < 0 then v = v + 256 end
  return v
end
local regs = {
  DISPCNT = 0x00, BGCNT0 = 0x08, BGCNT1 = 0x0A, BGCNT2 = 0x0C, BGCNT3 = 0x0E,
  HOFS0 = 0x10, VOFS0 = 0x12, HOFS1 = 0x14, VOFS1 = 0x16,
  HOFS2 = 0x18, VOFS2 = 0x1A, HOFS3 = 0x1C, VOFS3 = 0x1E,
}
L.on_frame(function(fr)
  if fr ~= at or done then return end
  done = true
  for k, o in pairs(regs) do
    local v = rd(0x04000000 + o) + rd(0x04000000 + o + 1) * 256
    L.log(string.format("%-8s = %04X", k, v))
  end
  local t = {}
  for i = 0, 511, 2 do
    t[#t + 1] = string.format("%04X", rd(0x05000000 + i) + rd(0x05000000 + i + 1) * 256)
  end
  L.log("PLTT " .. table.concat(t, " "))
  for _, lo in ipairs({0, 0x7800}) do
    for a = lo, lo + 0x0FF0, 0x10 do
      local row = {}
      for i = 0, 0x0F, 2 do
        row[#row + 1] = string.format("%04X", rd(0x06000000 + a + i)
          + rd(0x06000000 + a + i + 1) * 256)
      end
      L.log(string.format("VRAM %04X %s", a, table.concat(row, " ")))
    end
  end
end)
