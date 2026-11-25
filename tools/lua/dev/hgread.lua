-- Log distinct CPUs that read a list of ROM ranges, with the first address each PC saw.
-- Finds the routine that walks the chrome descriptor tables and the HG decoder it calls.
--   emu.py ROM [--state-in S] [--route R] --script tools/lua/dev/hgread.lua
--        --var "HR_RANGES=0x082CE300:0x082CE440,0x082D3000:0x082D5000"
local frame = 0
L.on_frame(function(fr) frame = fr end)
local ranges = {}
for lo, hi in (HR_RANGES or "0x082CE300:0x082CE440"):gmatch("0x(%x+):0x(%x+)") do
  ranges[#ranges + 1] = { tonumber(lo, 16), tonumber(hi, 16) }
end
local hits, n = {}, 0
local function note(a, v)
  local pc = L.pc()
  if not hits[pc] then
    hits[pc] = true
    n = n + 1
    if n <= 60 then
      L.log(string.format("f=%d read %08X val=%08X pc=%08X", frame, a, v or 0, pc))
    end
  end
end
for _, r in ipairs(ranges) do
  L.on_read(r[1], r[2], L.safe(note))
  L.log(string.format("hgread: hooked reads %08X-%08X", r[1], r[2]))
end
