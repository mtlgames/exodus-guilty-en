-- Play chosen script instructions and shoot them (tools/pictures.py): title cards, credits, place labels, EXE strings.
-- Load after warp.lua with HOLD=1, VIEW=1, VIEW_LIST and VIEW_END as for viewer.lua. The list holds
--   {"hex bytes", shoot after n frames or 0, text pointer or 0, "name"}
-- An instruction with a shot time must last longer than that (a wait op). A text pointer replaces the string of a
-- dialogue op (0x3B) or a place label op (0x6E); a dialogue page is shot at its wait, then circle goes on.
-- Shots: <name>.png, each logged as "SHOT <name> <frame>".
-- With NATIVE_FROM, NATIVE_TO, NATIVE_WAIT instead of VIEW_LIST the script's own code plays between those offsets.
local list = VIEW_LIST and dofile(ROOT .. VIEW_LIST)
local WAIT_TEXT = 0x8000FE00  -- unused low RAM: "\s\h", wait for a button and clear

local function mem(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v end
local function u32(a) return mem(a) + mem(a + 1) * 256 + mem(a + 2) * 65536 + mem(a + 3) * 16777216 end
local function gpr() return PCSX.getRegisters().GPR.n end

local code, at, item, due, page = nil, 0, nil, nil, nil

local function shoot(n)
  L.shot(item[4] .. ".png")
  L.log("SHOT " .. item[4] .. " " .. n)
end

L.on_exec(0x80028A34, function()  -- a script image was loaded (a1)
  local image = gpr().a1 % 0x100000000
  if VIEW_READY and u32(image + 12) == VIEW_END then code = image + 0x20 end
end)

L.on_exec(0x80024228, function()  -- the interpreter's loop: about to fetch one instruction
  if not code then return end
  if due then  -- the wait ended early: its picture is still on screen
    due = nil
    shoot(L.frame)
  end
  if NATIVE_FROM then  -- the script's own code from NATIVE_FROM to NATIVE_TO, shot late in each wait of NATIVE_WAIT frames
    local pc = gpr().gp % 0x100000000 + 0x1090
    if not item then
      item = {"", 0, 0, ""}
      for k = 0, 3 do poke(pc + k, math.floor((code - 0x20 + NATIVE_FROM) / 256 ^ k) % 256) end
    end
    local here = u32(pc)
    local offset, frames = here - code + 0x20, mem(here + 2) + 256 * mem(here + 3)
    if offset >= NATIVE_TO then
      L.log("STILLS done")
      L.stop()
      code = nil
    elseif mem(here) == 0x5D and frames >= NATIVE_WAIT then
      item[4] = string.format("page%04x", offset)
      due = L.frame + math.floor(frames * 3 / 4)
    end
    return
  end
  at = at + 1
  item = list[at]
  if not item then
    L.log("STILLS done")
    L.stop()
    code = nil
    return
  end
  local i = 0
  for byte in item[1]:gmatch("..") do
    poke(code + i, tonumber(byte, 16))
    i = i + 1
  end
  local pc = gpr().gp % 0x100000000 + 0x1090
  for k = 0, 3 do poke(pc + k, math.floor(code / 256 ^ k) % 256) end
  due = item[2] > 0 and L.frame + item[2] or nil
end)

L.on_exec(0x80020A0C, function()  -- the dialogue op got its text pointer
  if not item or not code then return end
  if item[3] == 1 then
    for i, c in ipairs({0x5C, 0x73, 0x5C, 0x68, 0}) do poke(WAIT_TEXT + i - 1, c) end
    gpr().v0 = WAIT_TEXT
  elseif item[3] > 0 then gpr().v0 = item[3] end
end)
L.on_exec(0x80022840, function()  -- the place label op got its text pointer
  if item and code and item[3] > 0 then gpr().v0 = item[3] end
end)
L.on_exec(0x8002A874, function() if code then gpr().v0 = 0 end end)  -- no type-out
L.on_exec(0x80029C08, function() if item and code then page = L.frame + 3 end end)  -- a page wait

L.on_frame(function(n)
  if due and n >= due then
    due = nil
    shoot(n)
  elseif page and n >= page then
    page = nil
    shoot(n)
    L.press("circle", 3)
    L.press("-", 2)
  end
end)
