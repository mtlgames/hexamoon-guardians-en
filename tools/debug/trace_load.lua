-- RE probe: logs story-overlay loads (the scene id at gp+0x30) and every range handed to the text parser
-- 0x8002E19C(a0=start, a1=end). Needs --debugger.
--   emu.py CUE --out work/qa/trace --route ... --script tools/debug/trace_load.lua --debugger
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local seen = {}
L.on_exec(0x8001AE24, function()
  local r = PCSX.getRegisters().GPR.n
  local p = (r.gp + 0x30) % 0x200000
  L.log(string.format("script f%d id=%d gp=%08X ra=%08X", L.frame, mem[p] + mem[p + 1] * 256, r.gp, r.ra))
end)
for _, at in ipairs({ 0x8001AE40, 0x8001AE54 }) do
  L.on_exec(at, function()
    local r = PCSX.getRegisters().GPR.n
    local p = (r.gp + 0x30) % 0x200000
    L.log(string.format("script at %08X f%d id=%d s0=%d ra=%08X sp=%08X", at, L.frame, mem[p] + mem[p + 1] * 256, r.s0, r.ra, r.sp))
  end)
end
L.on_exec(0x8002E19C, function()
  local r = PCSX.getRegisters().GPR.n
  local a, e = r.a0 % 0x200000, r.a1 % 0x200000
  local s = ffi.string(mem + a, math.min(math.max(e - a, 0), 120))
  if seen[r.a0 .. s] then return end
  seen[r.a0 .. s] = true
  L.log(string.format("text f%d %08X ra=%08X %s", L.frame, r.a0, r.ra, (s:gsub("[%c]", "."))))
end)
