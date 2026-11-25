-- List Mesen's GBA memType ids and test which ones can read I/O registers (0x04000000)
-- and VRAM (0x06000000), so a probe can read live DISPCNT/BGxCNT values.
for k, v in pairs(emu.memType) do
  local ok, b = pcall(function() return emu.read(0x04000000, v) end)
  local ok2, c = pcall(function() return emu.read(0x06000000, v) end)
  L.log(string.format("memType %s = %s  io00=%s vram00=%s", k, tostring(v),
    tostring(ok and b or "err"), tostring(ok2 and c or "err")))
end
local bus = emu.memType.gbaSystemBus
if bus then
  L.log(string.format("bus: DISPCNT=%04X BG0CNT=%04X BG1CNT=%04X BG2CNT=%04X BG3CNT=%04X",
    emu.read(0x04000000, bus) % 65536, emu.read(0x04000008, bus) % 65536,
    emu.read(0x0400000A, bus) % 65536, emu.read(0x0400000C, bus) % 65536,
    emu.read(0x0400000E, bus) % 65536))
  L.log(string.format("bus: pal0=%04X vram0=%04X oam0=%04X",
    emu.read(0x05000000, bus) % 65536, emu.read(0x06000000, bus) % 65536,
    emu.read(0x07000000, bus) % 65536))
end
