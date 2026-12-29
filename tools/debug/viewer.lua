-- String viewer (tools/tour.py): show a list of script instructions through the game's own handlers, one after the other.
-- Load after warp.lua with HOLD=1, VIEW=1 and
--   VIEW_LIST: path (from the repo root) of a Lua file returning {{number, "hex bytes", kind}, ..}
--     number: logged as "TEXT <hex>" for textcover.py (0: no string); the bytes: one SCJM instruction;
--     kind: "text", "wait", "menu", "label" (a place label: shot as label<list position>.png), or any other word: just run it
--   VIEW_END: the script's code end, which identifies it at load
-- The scene is loaded by the warp (so its own text pool is in RAM) over a010's picture. Then each interpreter call gets
-- the next instruction, copied to the start of the script's code. Kind "wait" is a dialogue op whose text is
-- replaced by "\s\h" (wait, then clear): it ends a page the listed record leaves open.
-- Shots: p<shot>.png at every page wait and every menu, each logged as "PAGE <shot> <list position> <frame>".
local list = dofile(ROOT .. VIEW_LIST)
local STEP = 0x80024228        -- the interpreter's loop: about to fetch one instruction
local LOADED = 0x80028A34      -- a script image was loaded (a1)
local LOOKUP_DONE = 0x80020A0C -- the dialogue op got its text pointer (v0)
local TYPING = 0x8002A874      -- the dialogue printer sets its type-out flag from v0
local PAGE_WAIT = 0x80029C08   -- the page wait of \c and \s
local WAIT_TEXT = 0x8000FE00   -- unused low RAM
local SETTLE = 3               -- frames from the last glyph to a finished picture

local function mem(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v end
local function u32(a) return mem(a) + mem(a + 1) * 256 + mem(a + 2) * 65536 + mem(a + 3) * 16777216 end
local function put32(a, v)
  for i = 0, 3 do poke(a + i, math.floor(v / 256 ^ i) % 256) end
end
local function gpr() return PCSX.getRegisters().GPR.n end

local code            -- address of the script's first instruction, once the scene is loaded
local at, kind = 0, nil
local shots, shoot_at, pressed_at = 0, nil, nil
local menu_from, menu_presses = nil, 0
local label_at = nil
local function shoot_label()
  L.shot(string.format("label%04d.png", at - 1))  -- "at" is the pause by now
  label_at = nil
end

L.on_exec(LOADED, function()
  local image = gpr().a1 % 0x100000000
  if VIEW_READY and u32(image + 12) == VIEW_END then
    code = image + 0x20
    L.log(string.format("VIEW image %x frame %d", image, L.frame))
  end
end)

L.on_exec(STEP, function()
  if not code then return end
  if not kind then  -- first hide the place label and compass (op 0x8E), as scripts do before a book page
    kind = "hide"
    poke(code, 0x8E)
    poke(code + 1, 0)
    put32(gpr().gp % 0x100000000 + 0x1090, code)
    return
  end
  if label_at and kind == "pause" then shoot_label() end  -- the pause ended early: the label is still on screen
  at, pressed_at = at + 1, nil
  local item = list[at]
  if not item then
    L.log("VIEW done " .. shots)
    L.stop()
    kind = "end"
    return
  end
  kind = item[3]
  local i = 0
  for byte in item[2]:gmatch("..") do
    poke(code + i, tonumber(byte, 16))
    i = i + 1
  end
  put32(gpr().gp % 0x100000000 + 0x1090, code)
  if item[1] > 0 then L.log(string.format("TEXT %x", item[1])) end
  if kind == "label" then label_at = L.frame + 30 end  -- shot during the pause that follows it
  menu_from, menu_presses = kind == "menu" and L.frame or nil, 0
  if ITEMS_ALL then for a = 0x801F0F30, 0x801F0F34 do poke(a, 255) end end
end)

L.on_exec(LOOKUP_DONE, function()
  if code and kind == "wait" then
    for i, c in ipairs({0x5C, 0x73, 0x5C, 0x68, 0}) do poke(WAIT_TEXT + i - 1, c) end
    gpr().v0 = WAIT_TEXT
  end
end)
L.on_exec(0x80017E4C, function() if code then L.log("SPRITES exhausted at " .. at) end end)  -- letters go missing
L.on_exec(0x80021AD0, function() if code then L.log("SPRITES exhausted at " .. at) end end)  -- no glyph slot (font.asm)
L.on_exec(TYPING, function() if code then gpr().v0 = 0 end end)
L.on_exec(PAGE_WAIT, function()
  pressed_at = nil
  -- the first page also waits for the box to open and the picture to light up
  if code and kind ~= "end" then shoot_at = L.frame + (shots == 0 and 60 or SETTLE) end
end)

local function take(n)
  shots = shots + 1
  L.shot(string.format("p%04d.png", shots))
  L.log(string.format("PAGE %d %d %d", shots, at, n))
end

L.on_frame(function(n)
  if not code or kind == "end" then return end
  if label_at and n >= label_at then
    shoot_label()
  elseif shoot_at and n >= shoot_at then
    take(n)
    shoot_at = nil
    pressed_at = n
    L.press("circle", 3)
    L.press("-", 2)
  elseif pressed_at and n >= pressed_at + 30 then  -- the game missed it on a slow frame: nothing moved since
    pressed_at = n
    L.press("circle", 3)
    L.press("-", 2)
  elseif menu_from and n >= menu_from + 40 and L.route_done() then
    -- a menu: shoot it, walk the cursor down once for a second look, then choose
    menu_presses = menu_presses + 1
    if menu_presses > 6 then error("menu never closed: list position " .. at) end
    take(n)
    L.press("circle", 4)
    L.press("-", 2)
    menu_from = n
  end
end)
