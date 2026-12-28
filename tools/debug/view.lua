-- Window viewer (docs/re/debug.md): draws whole message windows, plate and rows, through the game's own routines, one
-- after the other. Use after warp.lua: tools/view.py makes the list and starts the runs.
--   LIST='work/qa/view/b01.tsv'   rows: name, bank file ("-" for the program), name routine or 0, address[,address..],
--                                 one code per address, logged as TEXT <code> when the parser reads that row
-- The first line the host scene draws returns into a stub in scratch RAM instead. The stub waits for a job in the
-- mailbox, opens the window, appends the rows, runs the typing step until the last letter is out and clears the job.
-- The bank named by the job is copied over the host's overlay first (the host never runs again).
local mem = PCSX.getMemPtr()
local ffi = require("ffi")
local STUB, BOX, BANK, BANK_MAX = 0x800ef400, 0x800ef700, 0x800de480, 0x10b80
local function off(a) return a % 0x200000 end
local function put32(a, n) for i = 0, 3 do mem[off(a) + i] = math.floor(n / 256 ^ i) % 256 end end
local function get32(a) local n = 0; for i = 3, 0, -1 do n = n * 256 + mem[off(a) + i] end; return n end

local code = {}
local function emit(...) for _, w in ipairs({ ... }) do code[#code + 1] = w end end
local function here() return STUB + 4 * #code end
local function jal(a) emit(0x0c000000 + (a % 0x10000000) / 4, 0) end
local function branch(op, target) emit(op + ((target - here()) / 4 - 1) % 65536, 0) end

emit(0x3c100000 + 0x800f, 0x26100000 + (BOX - 0x800f0000) % 65536) -- s0 = mailbox: +0 busy, +4 routine, +8.. rows
local wait = here()
jal(0x8001da6c)                    -- the game's frame step
emit(0x8e080000, 0)                -- lw t0,0(s0)
branch(0x11000000, wait)           -- beqz t0,wait
emit(0x8e190004, 0, 0x0320f809, 0) -- lw t9,4(s0); jalr t9
for i = 0, 2 do
  emit(0x8e040008 + 4 * i, 0, 0x10800003, 0) -- lw a0,row; beqz a0, past the call
  jal(0x8001a2a0)
end
local step = here()
jal(0x8002d534)                    -- type one letter
emit(0x93880180, 0x93890182, 0)    -- lbu t0,180(gp); lbu t1,182(gp)
branch(0x15090000, step)           -- bne t0,t1,step
emit(0xae000000)                   -- busy = 0
emit(0x08000000 + (wait % 0x10000000) / 4, 0)

local jobs, now, started, loaded, settle, since = {}, 0, false, nil, 0, 0
local lines = 0
for line in io.lines(ROOT .. LIST) do
  local name, bank, fn, rows, codes = line:match("^([^\t]+)\t([^\t]+)\t(%x+)\t([%x,]+)\t([%x,]+)%s*$")
  if not name then error("view.lua: bad row " .. line) end
  local j = { name = name, bank = bank, fn = tonumber(fn, 16), rows = {}, code = {} }
  for a in rows:gmatch("%x+") do j.rows[#j.rows + 1] = tonumber(a, 16) end
  local i = 0
  for c in codes:gmatch("%x+") do i = i + 1; j.code[j.rows[i]] = c end
  jobs[#jobs + 1] = j
end

L.on_exec(0x8002E19C, function()
  local r = PCSX.getRegisters().GPR.n
  local a = r.a0 % 0x100000000
  if started then -- the parser took a row of this window: what textcover.py counts
    local c = jobs[now] and jobs[now].code[a]
    if c then L.log("TEXT " .. c) end
    return
  end
  if a < BANK or a >= 0x800ef000 or L.frame < 2300 then return end
  lines = lines + 1
  if lines < (STARTAT or 5) then return end -- the host's first windows load the plate picture
  started = true
  put32(BOX, 0)
  for i, w in ipairs(code) do put32(STUB + 4 * (i - 1), w) end
  put32(r.sp + 0x10, STUB)
  r.a1 = r.a0
  L.log("VIEWER frame " .. L.frame)
end)

L.on_frame(function(n)
  if not started then return end
  if now > 0 then
    if get32(BOX) ~= 0 then
      settle = 0
      if n - since > 1200 then L.fail("view.lua: stuck on " .. jobs[now].name) end
      return
    end
    settle = settle + 1
    if settle < (SETTLE or 4) then return end
    L.shot(jobs[now].name)
    L.log("SHOWN " .. jobs[now].name)
  end
  now = now + 1
  local j = jobs[now]
  if not j then L.log("DONE " .. #jobs); L.stop(); return end
  if j.bank ~= "-" and j.bank ~= loaded then
    local f = assert(io.open(ROOT .. j.bank, "rb"))
    local data = f:read("*a")
    f:close()
    ffi.copy(mem + off(BANK), data, math.min(#data, BANK_MAX))
    loaded = j.bank
  end
  put32(BOX + 4, j.fn == 0 and 0x8002eb94 or j.fn)
  for i = 1, 3 do put32(BOX + 4 + 4 * i, j.rows[i] or 0) end
  put32(BOX, 1)
  settle, since = 0, n
end)
