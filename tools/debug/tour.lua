-- Natural tour (docs/re/debug.md): plays on from the warp and shoots every message window when it is complete. Use after
-- warp.lua, without MASHN; tools/tour.py starts the runs.
--   STOP="2000,2010"  scene ids that end the run when the loader takes one of them (they have a run of their own)
--   IDLE=N            with no window finished for N frames press a key: battles, choices, movies
--   IDLEKEY="circle,cross,.."  keys pressed in turn (default circle)
--   SEED=N            on a battle map: keys drawn at random (weights in FIGHT), the same ones for the same seed
--   GOD=1             battle map: enemies have 1 hit point left, the player's units never run out
--   IDLESHOT=N        a shot at every N-th idle press (default 8)
--   SNAP=N            a shot every N frames (the credits)
-- A window ends in 80048D14 (on a battle map 80031470), which waits for circle: the shot is taken there, named by its number, and circle pressed.
local mem = PCSX.getMemPtr()
local keys, turn = {}, 0
for k in tostring(IDLEKEY or "circle"):gmatch("[%w%+]+") do keys[#keys + 1] = k end
local stops = {}
for id in tostring(STOP or ""):gmatch("%d+") do stops[tonumber(id)] = true end
local FIGHT = { "circle", "circle", "circle", "circle", "up", "down", "left", "right", "cross", "square" }
local count, due, acted, idles = 0, nil, 0, 0
local running, first = false, nil

-- Units on a battle map: 32 slots of 32 bytes from 800736A0: +2 side (3 player, 2 enemy), +3 flags (1|2 gone), +4/+6
-- cell, +0x14 u16 hit points (Foyson). A loaded map has at least one unit of each side.
local UNITS = 0x736a0
local function u16(a) return mem[a] + 256 * mem[a + 1] end
local function sides()
  local mine, theirs = 0, 0
  for i = 1, 31 do
    local u = UNITS + 32 * i
    if mem[u + 3] % 4 == 0 or mem[u + 3] % 4 == 1 and mem[u + 2] == 3 then
      if mem[u + 2] == 3 then mine = mine + 1 elseif mem[u + 2] == 2 then theirs = theirs + 1 end
    end
  end
  return mine, theirs
end
local full = {}
local function god()
  for i = 1, 31 do
    local u = UNITS + 32 * i
    local hp = u16(u + 0x14)
    if hp > 0 and mem[u + 2] == 2 then
      mem[u + 0x14], mem[u + 0x15] = 1, 0
    elseif mem[u + 2] == 3 and hp > 0 then
      full[i] = math.max(full[i] or 0, hp)
      mem[u + 0x14], mem[u + 0x15] = full[i] % 256, math.floor(full[i] / 256)
    end
  end
end

local dice = tonumber(SEED or 0)
local function roll(n) -- a small generator of its own: math.random differs between builds of the emulator
  dice = (dice * 1103 + 12345) % 65536
  return math.floor(dice / 7) % n + 1
end

-- The screen can be blank for a frame while the text is switched (2 to 3 frames after the call); the battle map's
-- routine types its text itself, after the call.
for a, wait in pairs({ [0x80048D14] = 6, [0x80031470] = 90 }) do
  L.on_exec(a, function()
    if not running then return end
    count = count + 1
    due = L.frame + wait
    L.log(string.format("WINDOW n%04d frame %d ra=%08X", count, L.frame, PCSX.getRegisters().GPR.n.ra % 0x100000000))
  end)
end

L.on_exec(0x80047D48, function() -- the movie player
  if running then L.log(string.format("MOVIE %d frame %d", PCSX.getRegisters().GPR.n.a0, L.frame)) end
end)

local function scene() return mem[0x73338] + 256 * mem[0x73339] + 65536 * mem[0x7333a] end

L.on_exec(0x8001AE44, function()
  local id = scene()
  if not running then
    if L.frame > 2300 and L.route_done() then running, first, acted = true, id, L.frame end
  elseif id ~= first and stops[id] then
    L.log("CHAIN " .. id .. " frame " .. L.frame)
    L.stop()
  end
end)

-- A battle script calls the player's phase (800478F8) or the enemies' (80045E78) until one returns non-zero, with
-- the reason in the u16 at 8007B04A: 1 is won, any other number plays that event of the battle. FORCE=1 writes
-- "return 1" over both and counts the reason 2, 3 .. LASTEVENT, then 1: every event talk, then the ending scenes.
local forced, reason = false, 1
for _, a in ipairs({ 0x800478F8, 0x80045E78 }) do
  L.on_exec(a, function()
    if not (FORCE and running) then return end
    reason = reason < (LASTEVENT or 8) and reason + 1 or 1
    mem[0x7B04A], mem[0x7B04B] = reason, 0
    if reason == 1 then
      mem[0x7B8AE] = 0 -- 21300 fights on while this byte is set
      local id = scene() -- 20600 and 21000 fight on until each of these bits of the u16 at 8007B056 is set
      if (id == 20600 or id == 21000) and mem[0x7B057] < 0x70 then mem[0x7B057] = mem[0x7B057] % 16 + 0x70 end
    end
    L.log("EVENT " .. reason .. " frame " .. L.frame)
  end)
end
local function force()
  for _, a in ipairs({ 0x478f8, 0x45e78 }) do
    for i, b in ipairs({ 0x08, 0x00, 0xe0, 0x03, tonumber(FORCE), 0x00, 0x02, 0x24 }) do mem[a + i - 1] = b end
  end
  PCSX.invalidateCache()
  forced = true
  L.log("FORCE frame " .. L.frame)
end

L.on_frame(function(n)
  if FORCE and not forced and n > 1500 then force() end
  if not running then return end
  local id = scene()
  local map = SEED and id >= 20000 and id < 23000
  if GOD and map and n % 10 == 0 then god() end
  if SNAP and n % SNAP == 0 then L.shot(string.format("i%06d", n)) end
  if due then
    if n >= due then
      L.shot(string.format("n%04d", count))
      L.press(MASHKEY or "circle", 4)
      due, acted = nil, n
    end
  elseif n - acted >= (map and 24 or IDLE or 150) and L.route_done() then
    turn = turn % #keys + 1
    L.press(map and FIGHT[roll(#FIGHT)] or keys[turn], 4)
    acted = n
    idles = idles + 1
    if idles % (IDLESHOT or 8) == 0 then
      L.shot(string.format("i%06d", n))
      if map then L.log(string.format("MAP frame %d units %d:%d", n, sides())) end
    end
  end
end)
