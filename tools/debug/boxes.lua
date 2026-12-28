-- Use alongside warp.lua. Trace window at parse time and actual sprite positions.
local mem = PCSX.getMemPtr()
local function u16(a)
  local p = a % 0x200000
  return mem[p] + 256 * mem[p+1]
end
local pen = 0x8007afe0
local shots = {}
local seen = {}
local function put32(a, n)
  for i=0,3 do mem[(a+i)%0x200000]=math.floor(n/256^i)%256 end
end
local function jal(a) return 0x0c000000 + (a%0x10000000)/4 end
local function probe(r, a)
  -- Divert the return from 2ED08 after entering the requested overlay.
  -- Nothing on the disc or memory card is changed. No stale savestate.
  local stub, arg = 0x800ef000, 0x800ef100
  local code = {}
  local function emit(w) code[#code+1]=w end
  local function call(pc, a0, a1)
    emit(0x3c040000+math.floor(a0/65536))
    emit(0x34840000+a0%65536)
    emit(0x3c050000+math.floor(a1/65536))
    emit(jal(pc))
    emit(0x34a50000+a1%65536)
  end
  if PROBE=="disc" then
    call(0x8001d260,1,0)
  elseif PROBE=="error" then
    call(0x8001c10c,0x800de484,0)
  elseif PROBE=="choice" then
    call(0x800e5d90,0,arg)
  elseif PROBE=="slots" then
    -- Synthetic card directory in scratch. Use the real slot formatter and list.
    for i=0,0x300 do mem[arg%0x200000+i]=0 end
    put32(0x8007336c,arg)
    put32(arg+0x200,3723)
    put32(arg+0x204,10100)
    call(0x8001f1fc,0,0)
  else error("invalid probe") end
  local wait = stub+4*#code
  emit(jal(0x8001da6c))
  emit(0)
  emit(0x08000000+(wait%0x10000000)/4)
  emit(0)
  for i,w in ipairs(code) do put32(stub+4*(i-1),w) end
  put32(r.sp+0x10,stub)
  r.a1=r.a0
  L.log("PROBE "..PROBE.." "..L.frame)
end
local started=false
local titleIndex=nil
-- The BIOS title never goes through the game's parser. Preview its 14
-- original-width SJIS cells in the slot header via the legacy glyph path.
L.on_exec(0x8002e640,function()
  if titleIndex then
    local r=PCSX.getRegisters().GPR.n
    local p=0x1068c+titleIndex*2
    r.v0=mem[p]*256+mem[p+1]
    titleIndex=titleIndex+1
    if titleIndex==14 then titleIndex=nil end
  end
end)
L.on_exec(0x8002E19C, function()
  local r = PCSX.getRegisters().GPR.n
  local a = r.a0 % 0x100000000
  local f = L.frame
  if PROBE=="slots" and a==0x8001079c then
    titleIndex=0
    for i=0,13 do mem[0xef600+i]=128 end
    r.a0=0x800ef600
    r.a1=0x800ef60e
  end
  local trigger = a>=0x800de480 and a<0x800ef000 and f>2300
  if PROBE=="slots" then trigger = f>2300 and u16(pen+4)==22 end
  if not started and trigger then
    started=true
    if PROBE then probe(r,a); return end
    if TORTURE then
      local buf=0xef000
      local p=buf
      for i=32,126 do
        if i==64 or i==96 then mem[p]=64; p=p+1 end
        mem[p]=i+96
        p=p+1
        if i==32 then mem[p]=128; p=p+1 end
      end
      r.a0=0x80000000+buf
      r.a1=0x80000000+p
      shots[f+150]="ascii"
    end
  end
  local dims = string.format("%d_%d_%d_%d",u16(pen+4),u16(pen+6),u16(pen+8),u16(pen+10))
  L.log(string.format("BOX %08X %d %s pen=%d,%d gap=%d,%d dir=%d len=%d", a,f,dims,
    u16(pen),u16(pen+2),u16(pen+12),u16(pen+14),u16(pen+16),r.a1-r.a0))
  if not seen[dims] or ALL_BOXES then
    shots[f + (DELAY or 110)] = string.format("box_%06d_%s",f,dims)
    seen[dims] = true
  end
  if PROBE and started then shots[f+90]="probe" end
end)
L.on_exec(0x8002D7C4, function()
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("GLYPH %d %04X %d %d",L.frame,u16(r.s1),u16(pen),u16(pen+2)))
end)
L.on_frame(function(n)
  if shots[n] then L.shot(shots[n]) end
end)
