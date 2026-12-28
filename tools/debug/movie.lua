-- Subtitle shots (tools/movie_tour.py): after warp.lua with MOVIE=N and no SCENE. The subtitle module keeps the number
-- of the movie frame on screen at 801235FC (tools/subtitles.asm); AT="12:a,40:b" takes shot a when frame 12 is up, and
-- the run ends after the last one.
local mem = PCSX.getMemPtr()
local want = {}
for f, name in tostring(AT):gmatch("(%d+):([%w_%-]+)") do want[#want + 1] = { tonumber(f), name } end
local on, nextOne = false, 1
L.on_exec(0x80047D48, function()
  local r = PCSX.getRegisters().GPR.n
  on = r.a0 == tonumber(MOVIE)
  for i = 0, 3 do mem[0x1235FC + i] = 0 end
end)
L.on_frame(function(n)
  if not on then return end
  local f = mem[0x1235FC] + 256 * mem[0x1235FD]
  local w = want[nextOne]
  if f >= w[1] then
    L.shot(w[2])
    L.log(string.format("CUE %s movie frame %d at %d", w[2], f, n))
    nextOne = nextOne + 1
    if not want[nextOne] then on = false; L.stop() end
  end
end)
