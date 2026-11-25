-- Print the live GBA display registers (system bus) and dump video RAM at frame DUMP_AT
-- (default FRAMES-1). dump_ppu's .io.bin is open-bus garbage on GBA, so read the registers
-- through emu.read(addr, gbaMemory) to learn each BG's real char/map base and offsets.
--   emu.py ROM --state-in S --frames 140 --script tools/lua/dev/ui_probe.lua --var DUMP_AT=140
local at = DUMP_AT or (FRAMES and FRAMES - 1)
assert(at, "set --frames or --var DUMP_AT=N")

local regs = {
  { 0x00, "DISPCNT" }, { 0x04, "DISPSTAT" }, { 0x06, "VCOUNT" },
  { 0x08, "BG0CNT" }, { 0x0A, "BG1CNT" }, { 0x0C, "BG2CNT" }, { 0x0E, "BG3CNT" },
  { 0x10, "BG0HOFS" }, { 0x12, "BG0VOFS" }, { 0x14, "BG1HOFS" }, { 0x16, "BG1VOFS" },
  { 0x18, "BG2HOFS" }, { 0x1A, "BG2VOFS" }, { 0x1C, "BG3HOFS" }, { 0x1E, "BG3VOFS" },
  { 0x60, "WIN0H" }, { 0x64, "WIN0V" }, { 0x68, "WIN1H" }, { 0x6C, "WIN1V" },
  { 0x70, "WININ" }, { 0x72, "WINOUT" }, { 0x74, "MOSAIC" },
  { 0x78, "BLDCNT" }, { 0x7A, "BLDALPHA" }, { 0x7C, "BLDY" },
}

local function rd16(a)
  local v = emu.read(a, emu.memType.gbaMemory)
  if v < 0 then v = v + 65536 end
  return v % 65536
end

L.on_frame(function(f)
  if f ~= at then return end
  local out = {}
  for _, r in ipairs(regs) do
    out[#out + 1] = string.format("%s=%04X", r[2], rd16(0x04000000 + r[1]))
  end
  L.log("regs " .. table.concat(out, " "))
  for i = 0, 127 do
    local y = rd16(0x07000000 + i * 8)
    local c1 = rd16(0x07000000 + i * 8 + 2)
    local tno = rd16(0x07000000 + i * 8 + 4)
    if y ~= 0 or c1 ~= 0 or tno ~= 0 then
      L.log(string.format("obj%3d y=%3d x=%3d shape=%d tile=%3d palspr=%d prio=%d fx=%d fy=%d",
        i, y % 512, c1 % 512, (c1 // 8192) % 4, tno % 1024, (c1 // 4096) % 16,
        (c1 // 1024) % 4, (c1 // 256) % 2, (c1 // 512) % 2))
    end
  end
  L.dump_ppu(string.format("ppu_%06d", f))
end)
