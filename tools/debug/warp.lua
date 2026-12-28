-- Debug warp: from a cold boot, start New Game and reach SCENE (how: docs/re/debug.md). Run with --debugger.
--   python -X utf8 tools/skillrun.py emu.py <cue> --out work/qa/warp --script tools/debug/warp.lua ^
--     --var "SCENE='a010'" --debugger --frames 4600
-- SCENE: a script name in lower case (tools/debug/scene_table.lua) or a menu in MENUS below.
-- STRING=n (string viewer): the dialogue box shows the scene's text-pool record n, then n+1, ... one per box.
-- The run presses circle until the scene's first dialogue box and stops 150 frames later (else at --frames).
-- NEXT=1: keep pressing, so the following boxes (with STRING, the following records) appear.
-- SCENE_FLAG/SCENE_VAL (from scene_states.py): the byte at SCENE_FLAG is set to SCENE_VAL once the scene is proven.

local RUN_SCRIPT = 0x800282FC    -- run(name in a0, ...): the first call after New Game is "a_start"
local JUMP_LOAD = 0x8001FC60     -- the script-jump op, about to load the script named by s0
local PARENT = "a010"            -- first area of chapter A: a plain background, a talk, then a jump to a020
local TEXT_LOOKUP = 0x80028E4C   -- text pointer = table[a0] (table at 0x801EAAE8, filled by the script load)
local SCRIPT_HEADER = 0x801EA7BC -- the running script's SCJM header (the image itself moves per script)
local MESSAGE_RA = 0x80020A0C    -- return address of the dialogue op's text lookup
local PART = 0x80092314         -- chapter part: 0 Ales (A*), 1 Kasumi (B*), 2 Sui (C*)
local NAME_BUF = 0x8000FF00      -- unused low RAM for the scene name we pass to run()

local SCENES = dofile(ROOT .. "tools/debug/scene_table.lua")
-- New Game: title (frame 2100), down, circle, card, circle, "start this era", Start skips the movie.
local NEWGAME = "2100 -;6 down;30 -;6 circle;700 -;6 circle;200 -;6 circle;300 -;6 start"
local MENUS = {
  menu_title = "2100 -",
  menu_option = "2100 -;6 down;30 -;6 down;30 -;6 circle",
  menu_load = "2100 -;6 circle",
  menu_charsel = "2100 -;6 down;30 -;6 circle;700 -",
}
-- Menus opened from the field: New Game into PARENT, talk until the field cursor is free, then the button.
local FIELD_MENUS = {
  menu_system = "6 start;150 -",
  menu_items = "6 triangle;150 -",
  menu_map = "6 square;150 -",
  menu_log = "6 r1;150 -",
  menu_save = "6 start;60 -;6 down;20 -;6 down;20 -;6 circle;200 -;6 circle;200 -;6 circle;500 -;6 circle;600 -",
}
local TO_FIELD = "340 -;" .. ("60 -;6 circle;"):rep(45) .. "200 -"

local function mem(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v end
local function u32(a) return mem(a) + mem(a + 1) * 256 + mem(a + 2) * 65536 + mem(a + 3) * 16777216 end

local function press(route)
  for step in route:gmatch("[^;]+") do
    local frames, keys = step:match("^(%d+) (.+)$")
    L.press(keys, tonumber(frames))
  end
end

local scene = SCENE and SCENE ~= "" and SCENE or nil
if not scene then
  -- no warp (scene_states.py --sav-cases): only report the flag
  if SCENE_FLAG then
    local last
    L.on_frame(function(n)
      local ok = mem(SCENE_FLAG) == SCENE_VAL
      if ok ~= last then L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. "- frame " .. n) end
      last = ok
    end)
  end
  return
end
local field = FIELD_MENUS[scene]
local row, menu = SCENES[scene], MENUS[scene]
if not row and not menu and not field then error("warp.lua: no scene " .. scene) end
if field then row = {0} end

local function prove()
  if SCENE_FLAG then poke(SCENE_FLAG, SCENE_VAL) end
  L.log("REACHED " .. scene .. " frame " .. L.frame)
end

local function set_name(s)
  for i = 1, #s do poke(NAME_BUF + i - 1, s:byte(i)) end
  poke(NAME_BUF + #s, 0)
end

local message_frame  -- frame of the current script's first dialogue box
local proven, redirected, jumped = false, false, false
local jump_frame
if menu then
  press(menu)
  if SCENE_FLAG then poke(SCENE_FLAG, 0) end
else
  press(NEWGAME)
  if field then
    press(TO_FIELD)
    press(field)
  end
  -- Many scripts (hotspot areas) draw no background of their own, so the parent runs first until it is on screen.
  L.on_exec(RUN_SCRIPT, function()
    if redirected then return end
    redirected = true
    set_name(PARENT)
    poke(PART, row[1])
    local r = PCSX.getRegisters()
    r.GPR.n.a0 = NAME_BUF
    if scene == PARENT and not VIEW or field then jumped, jump_frame = true, L.frame end
    L.log("WARP " .. scene .. " frame " .. L.frame)
  end)
  -- The parent's first jump (to a020, after its opening talk) loads the scene instead: the name pointer in s0 and
  -- the op's own copy of the name at sp+0x10 are both replaced.
  L.on_exec(JUMP_LOAD, function()
    if jumped or not redirected then return end
    jumped, jump_frame, message_frame = true, L.frame, nil
    set_name(scene)
    local r = PCSX.getRegisters()
    r.GPR.n.s0 = NAME_BUF
    local copy = r.GPR.n.sp % 0x200000 + 0x10
    for i = 0, #scene do poke(copy + i, mem(NAME_BUF + i)) end
    VIEW_READY = true  -- viewer.lua: the next script loaded is the scene
    L.log("JUMP " .. scene .. " frame " .. L.frame)
  end)
  local next_index = tonumber(STRING)
  L.on_exec(TEXT_LOOKUP, function()
    local r = PCSX.getRegisters()
    -- only the dialogue op (0x3B): captions, choices and item labels keep their own text
    if not redirected or r.GPR.n.ra % 0x100000000 ~= MESSAGE_RA then return end
    message_frame = message_frame or L.frame
    if not next_index or not jumped then return end
    L.log(string.format("TEXT %s:%d (was %d) frame %d", scene, next_index, r.GPR.n.a0, L.frame))
    r.GPR.n.a0 = next_index
    next_index = next_index + 1
  end)
end

-- A picture is up: the sampled pixels take many values. A black screen, a white flash or a fade has few (bit 15 of a
-- 16-bit pixel is masked off: a black screen can carry it).
local function screen_has_content()
  local shot = PCSX.GPU.takeScreenShot()
  local data = tostring(shot.data)
  local seen, distinct = {}, 0
  for i = 1, #data - 1, 422 do
    local lo, hi = data:byte(i, i + 1)
    local v = lo + (hi % 128) * 256
    if not seen[v] then seen[v], distinct = true, distinct + 1 end
  end
  return distinct >= 32
end

local flagged, lit_checks = false, 0
L.on_frame(function(n)
  if SCENE_FLAG and n == 1 then poke(SCENE_FLAG, 0) end
  if not proven then
    if menu or field then
      if n > 2100 and L.route_done() then proven = true end
    -- the header copy's words 3 and 4 are RAM pointers (load address + offset): only their difference is fixed
    elseif jumped and u32(SCRIPT_HEADER) == 0x4D4A4353
        and u32(SCRIPT_HEADER + 12) - u32(SCRIPT_HEADER - 4) == row[3]
        and u32(SCRIPT_HEADER + 16) - u32(SCRIPT_HEADER - 4) == row[4]
        -- ANY_SIZE (the English disc): the code offsets above identify the script
        and (ANY_SIZE or u32(SCRIPT_HEADER + 4) == row[2] or u32(SCRIPT_HEADER + 4) == EXPECT_SIZE) then
      proven = true
    end
  end
  if proven and not flagged then
    flagged = true
    prove()
  end
  if field then
    if proven and flagged then L.stop() end
  elseif redirected and L.route_done() and not (HOLD and jumped) then
    -- Press on through intro movies and fades until a box is on a visible screen; then end the run there.
    -- NEXT=1 (viewer) keeps pressing, one box after another, to the end of --frames.
    if n % 90 == 0 then
      local shown = message_frame and n >= message_frame + 150 and screen_has_content()
      -- a hotspot script has no box of its own: the parent's picture long after the jump is its proof
      if jumped and not message_frame then shown = n >= jump_frame + 900 and screen_has_content() end
      lit_checks = shown and lit_checks + 1 or 0
      if not jumped then
        lit_checks = 0
        L.press("circle", 6)  -- talk through the parent until it jumps
      elseif lit_checks >= 2 and flagged and not NEXT then L.stop()
      elseif lit_checks == 0 or NEXT then L.press("circle", 6) end
    end
  end
  if SCENE_FLAG then
    local ok = flagged and mem(SCENE_FLAG) == SCENE_VAL
    if ok ~= LAST_OK then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. scene .. " frame " .. n)
      LAST_OK = ok
    end
  end
end)
