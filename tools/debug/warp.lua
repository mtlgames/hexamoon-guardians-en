-- Debug warp and string viewer (docs/re/debug.md). From a cold boot it presses through to NEW GAME, then rewrites
-- the scene id the script loader is about to load. Needs emu.py --debugger.
--   emu.py CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='1100'" --frames 6000 --debugger
--   SCENE        a story/system overlay id (the table at 0x8006A994), or a name in NAMES below
--   DISC2=1      the CUE is disc 2
--   MASHN=N      after the warp, press MASHKEY (default circle) every N frames
--   AFTER="f btn;..."  a route played after the warp, in place of / before mashing
--   VIEW="1010:800DE4A4,1473:800E0000"  string viewer: every string the game draws from the loaded overlay is
--                replaced in turn by these (record id : address), read from VIEWDIR (default work/unpacked)
--   scene_states.py passes SCENE_FLAG/SCENE_VAL; SCENE_OK also needs the warp to have happened and text drawn
--                (or NOTEXT=1 in the NAMES entry, for scenes without any).
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local GP = 0x80073308
local ID = GP + 0x30
local OVERLAY, OVERLAY_END = 0x800DE480, 0x800EF000
local SCRATCH = 0x800EF000 -- past the largest overlay (ends 0x800EBE2C), below the 0x800F0000 load buffer

local function off(a) return a % 0x200000 end
local function peek(a) return mem[off(a)] end
local function peek16(a) return mem[off(a)] + mem[off(a) + 1] * 256 end

-- names for scenes that are more than "load this id". menu = keys pressed on the title menu (cursor on CONTINUE),
-- no id rewrite; the flag is then the title's id 0.
local NAMES = {
  title = { menu = {}, NOTEXT = true },
  load = { menu = { "circle" }, NOTEXT = true },
  option = { menu = { "down", "circle" }, NOTEXT = true },
  ["4020"] = { id = 4020, hold = 260 },
  -- the save menu: play the end of episode 1 until the script calls it (0x800206E4)
  save = { id = 1100, mash = 24, call = 0x800206E4, hold = 240 },
  -- sub-scripts that need images their parent loads (warped directly they hang on btCashChk): warp to the parent
  -- and mash through it to them
  ["2010"] = { id = 2000, mash = 24 },
  ["8010"] = { id = 8000, mash = 24 },
  ["3071"] = { id = 3070, mash = 24 },
  ["3080"] = { id = 3070, mash = 24 },
  ["5012"] = { id = 5010, mash = 24 },
  ["5014"] = { id = 5010, mash = 24 },
  ["5016"] = { id = 5010, mash = 24 },
  ["6020"] = { id = 6010, mash = 24 },
}

local scene = SCENE and tostring(SCENE) or nil
local entry = scene and (NAMES[scene] or { id = tonumber(scene) or error("warp.lua: no scene " .. scene) })
local warped = scene == nil
local drew, textAt = false, 0
local last -- frame the scene was proven

-- cold boot to the title menu, then NEW GAME
if scene and STATE_IN == nil then
  L.press("-", 200)
  for _ = 1, 8 do L.press("start", 6); L.press("-", 194) end
  L.press("-", 400)
  if entry.menu then
    for _, key in ipairs(entry.menu) do L.press(key, 6); L.press("-", 90) end
  else
    L.press("up", 6); L.press("-", 60); L.press("circle", 6)
  end
end

local after = {}
for frames, btn in tostring(AFTER or ""):gmatch("(%d+)%s+([%w%+%-]+)") do after[#after + 1] = { btn, tonumber(frames) } end

local function set_id(id) -- the loader reads a u32 (the narration is id 80000)
  for i = 0, 3 do mem[off(ID) + i] = math.floor(id / 256 ^ i) % 256 end
end

-- DISC2=1: the image is disc 2, whose NEW GAME asks for disc 1 (8001D260). The prompt becomes "jr ra; nop" until the
-- warp, so a scene of disc 2 plays with its own movies.
if DISC2 then
  local asked = {}
  L.on_frame(function(n)
    if n == 1500 then
      for i, b in ipairs({ 0x08, 0x00, 0xe0, 0x03, 0, 0, 0, 0 }) do asked[i], mem[0x1d260 + i - 1] = mem[0x1d260 + i - 1], b end
      PCSX.invalidateCache()
    elseif warped and asked[1] then
      for i, b in ipairs(asked) do mem[0x1d260 + i - 1] = b end
      asked = {}
      PCSX.invalidateCache()
    end
  end)
end

L.on_exec(0x8001AE40, function() -- the loader, just before it reads the scene id
  local id = peek16(ID) + peek16(ID + 2) * 65536
  if not warped and id == 1010 then
    set_id(entry.id)
    id, warped = entry.id, true
    L.log(string.format("WARP %s id %d frame %d", scene, entry.id, L.frame))
    for _, s in ipairs(after) do L.press(s[1], s[2]) end
  end
  if not last then drew = false end -- the proof is a line drawn by the scene now loading
  L.log(string.format("load %d frame %d", id, L.frame))
end)

-- Under --debugger the emulator sometimes pauses with no exception (2010, 5016, 8010 hung this way): the driver
-- ignores such a pause and the run waits for its timeout, so resume on the next tick.
WARPPAUSE = PCSX.Events.createEventListener("ExecutionFlow::Pause", function(ev)
  if not (ev and ev.exception) then PCSX.nextTick(function() PCSX.resumeEmulator() end) end
end)

if FILES then -- log every archive load after the warp (section, id, caller)
  L.on_exec(0x8001CC88, function()
    local r = PCSX.getRegisters().GPR.n
    if warped then L.log(string.format("file sec=%d id=%d ra=%08X", r.a0, r.a1, r.ra)) end
  end)
end

-- string viewer
local view, viewAt = {}, 0
for rec, addr in tostring(VIEW or ""):gmatch("(%d+):(%x+)") do view[#view + 1] = { tonumber(rec), tonumber(addr, 16) } end
local function file_string(id, addr)
  local dir = ROOT .. (VIEWDIR or "work/unpacked") .. "/"
  local f
  for index = 1471, 1566 do -- section 1 records: the overlays
    f = io.open(string.format("%s%04d_%d.bin", dir, index, id), "rb")
    if f then break end
  end
  if not f then error("warp.lua: no overlay " .. id .. " under " .. dir) end
  f:seek("set", addr - OVERLAY)
  local s = f:read(400)
  f:close()
  return (s:match("^[^%z]*"))
end

local called = false
if entry and entry.call then
  L.on_exec(entry.call, function()
    if warped and not called then called = true; L.log("CALL frame " .. L.frame) end
  end)
end

local shots = {}
if MOVIE then -- the next movie the scene plays is number MOVIE instead; shots every SHOTN frames for SHOTFOR
  L.on_exec(0x8004844C, function()
    local r = PCSX.getRegisters().GPR.n
    L.log(string.format("MOVIE %d for %d frame %d", tonumber(MOVIE), r.a0, L.frame))
    r.a0 = tonumber(MOVIE)
    for f = 0, tonumber(SHOTFOR or 900), tonumber(SHOTN or 60) do shots[L.frame + f] = string.format("movie_%05d", f) end
  end)
end

L.on_exec(0x8002E19C, function() -- text parser(a0 = start, a1 = end)
  local r = PCSX.getRegisters().GPR.n
  local a = r.a0
  if a < 0 then a = a + 0x100000000 end
  if a < OVERLAY or a >= OVERLAY_END then return end
  local len = r.a1 - r.a0
  local s = ffi.string(mem + off(a), math.max(math.min(len, 200), 0))
  if warped then drew, textAt = true, L.frame end
  if warped and viewAt < #view then
    viewAt = viewAt + 1
    local v = view[viewAt]
    local new = file_string(v[1], v[2])
    ffi.copy(mem + off(SCRATCH), new, #new)
    mem[off(SCRATCH) + #new] = 0
    r.a0 = SCRATCH
    r.a1 = SCRATCH + #new
    L.log(string.format("VIEW %d:%08X frame %d", v[1], v[2], L.frame))
    shots[L.frame + 150] =string.format("view_%d_%08X", v[1], v[2])
    return
  end
  L.log(string.format("text %08X frame %d %s", a, L.frame, (s:gsub("[%c]", "."))))
end)

local mashAt = 0
L.on_frame(function(n)
  if shots[n] then L.shot(shots[n]) end
  if entry and entry.menu and not warped and L.route_done() then
    warped = true
    L.log("WARP " .. scene .. " menu frame " .. n)
  end
  local every = entry and entry.mash or MASHN or 0
  if warped and scene and not entry.menu and not called and every > 0 and L.route_done() and n - mashAt >= every then
    mashAt = n
    L.press(MASHKEY or "circle", 6)
  end
  -- SCENE_OK latches: scripts chain into the next scene, so the run stops HOLD frames after the scene is proven
  -- and the state and proof shot are of the scene itself.
  if SCENE_FLAG and not last then
    local proof = drew or entry.NOTEXT
    if entry.call then proof = called end
    if warped and proof and peek(SCENE_FLAG) == SCENE_VAL then
      L.log("SCENE_OK " .. (scene or "-") .. " frame " .. n)
      last = n
    end
  elseif last and entry.hold then -- a scene that fades soon after: stop early
    if n >= last + entry.hold then L.stop() end
  elseif last and n >= last + (HOLD or 600) then
    -- stop just after a line was drawn, so the proof shot is not a fade between pictures
    if entry.NOTEXT or (textAt > last + 300 and n == textAt + 45) or n >= last + (HOLD or 600) + 2000 then L.stop() end
  end
end)
