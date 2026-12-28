-- Save and load screens (docs/re/debug.md). Use after warp.lua.
--   EVERY=N       a shot every N frames once the warp has happened
--   FILL=1        when a card directory has been read, its ten slots become the ten in SLOTS (RAM only)
--   MENUKEYS="60 circle;.."  keys after the warp, "frames to wait key", instead of circle every 90 frames
--   SAVEAS=6000   open the save menu at the warped scene's first line; the story goes on at this scene
--   SWAP="path.cue"  when the game asks for the other disc, put this image in the drive
-- A directory is at *(gp+0x64) + 0x200: twelve bytes a slot, u32 frames played (60 a second), u32 next scene, u16, u16.
local mem = PCSX.getMemPtr()
local GPX = 0x73308
local function get32(a) a = a % 0x200000; local n = 0; for i = 3, 0, -1 do n = n * 256 + mem[a + i] end; return n end
local function put32(a, n) a = a % 0x200000; for i = 0, 3 do mem[a + i] = math.floor(n / 256 ^ i) % 256 end end
local start, route, at = nil, {}, 0
for w, k in tostring(MENUKEYS or ""):gmatch("(%d+)%s+([%w%+%-]+)") do route[#route + 1] = { tonumber(w), k } end
local SLOTS = { { 21599999, 2000 }, { 21598200, 20100 }, { 1000000, 3000 }, { 5000000, 20300 }, { 6100, 4000 },
                { 21599999, 6000 }, { 3000000, 20500 }, { 17280000, 20700 }, { 720000, 9000 }, { 12345678, 10000 } }

L.on_exec(0x8001EA9C, function() -- formats one slot's row
  local base = get32(GPX + 0x64)
  if FILL and base >= 0x80000000 then
    for i, s in ipairs(SLOTS) do
      put32(base + 0x200 + 12 * (i - 1), s[1])
      put32(base + 0x204 + 12 * (i - 1), s[2])
    end
  end
end)

if SAVEAS then -- the first line the warped scene draws returns into a call of the save menu, next scene SAVEAS
  local STUB, called = 0x800ef400, false
  local function jump(op, a) return op * 0x4000000 + (a % 0x10000000) / 4 end
  L.on_exec(0x8002E19C, function()
    local r = PCSX.getRegisters().GPR.n
    local a = r.a0 % 0x100000000
    if called or L.frame < 2300 or a < 0x800de480 or a >= 0x800ef000 then return end
    called = true
    for i, w in ipairs({ 0x34040000 + tonumber(SAVEAS), jump(3, 0x800206E4), 0x34050000,
                         jump(3, 0x8001DA6C), 0, jump(2, STUB + 12), 0 }) do put32(STUB + 4 * (i - 1), w) end
    put32(r.sp + 0x10, STUB)
    r.a1 = r.a0
    L.log("SAVE MENU frame " .. L.frame)
  end)
end

-- After its lid was open the emulated drive answers every later command with an error (the original discs fail the same
-- way), so the image is changed with the lid shut: "the lid was opened", "ready" and the disc type are set here, the
-- search for the disc's own file and all later reads are real.
local swapped = false
if SWAP then
  L.on_exec(0x8001D528, function() if swapped then PCSX.getRegisters().GPR.n.v0 = 1 end end)
  L.on_exec(0x8001D538, function() PCSX.getRegisters().GPR.n.v0 = 1 end)
  L.on_exec(0x8001D564, function() PCSX.getRegisters().GPR.n.v0 = 4 end)
  L.on_exec(0x8001D578, function() L.log("DISC file search " .. PCSX.getRegisters().GPR.n.v0) end)
end

local swapAt
L.on_exec(0x8001D260, function()
  L.log("DISC asked " .. PCSX.getRegisters().GPR.n.a0 .. " frame " .. L.frame)
  if SWAP then swapAt = L.frame + 200 end
end)

L.on_frame(function(n)
  if not start then
    if n > 2300 and L.route_done() then start, at = n, n end
    return
  end
  if (n - start) % (EVERY or 60) == 0 then L.shot(string.format("m%05d", n - start)) end
  if n == swapAt then
    L.shot("disc_prompt")
    PCSX.CDRom.setIso(ROOT .. SWAP)
    swapped = true
    L.log("ISO " .. SWAP .. " frame " .. n)
  end
  if MENUKEYS then
    if route[1] and n - at >= route[1][1] then L.press(route[1][2], 5); at = n; table.remove(route, 1) end
  elseif n - at >= 90 then L.press("circle", 5); at = n end
end)
