-- srcprobe.lua - log PC of writes into a VRAM/OAM range (find who paints a label).
local lo = tonumber(os.getenv("PLO") or "0x06010C00", 16)
local hi = tonumber(os.getenv("PHI") or "0x06010DFF", 16)
local nmax = tonumber(os.getenv("PN") or "12")
local n = 0
local f = 0
L.on_frame(function() f = f + 1 end)
local m = 0
L.on_write(0x05000000, 0x0500000F, function(addr, val)
  if m < 3 then m = m + 1; L.log(string.format("PAL f=%d addr=%08X val=%02X pc=%08X", f, addr, val, L.pc())) end
end)
L.on_write(lo, hi, function(addr, val)
  if n < nmax then
    n = n + 1
    L.log(string.format("W f=%d addr=%08X val=%02X pc=%08X", f, addr, val, L.pc()))
  end
end)
