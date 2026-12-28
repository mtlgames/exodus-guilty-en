-- Play any movie from a cold boot: New Game's first movie is swapped for MOVIE (the captions' test).
--   python -X utf8 tools/skillrun.py emu.py <cue> --out work/qa/movie --debugger --script tools/debug/movie.lua ^
--     --var "MOVIE='MOV36'" --var "COUNT=990" --frames 7000 --shots 1000,2000
-- MOVIE: the movie, COUNT: how many of its frames to play. Without MOVIE the original name is logged.
local PLAYER_STORE = 0x8003996C  -- sw a1, the frame count
local NAME_CALL = 0x800399D0     -- a2 = the "MOVxx\name" part of the file name
local function b(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v end

for step in ("2100 -;6 down;30 -;6 circle;700 -;6 circle;200 -;6 circle;300 -"):gmatch("[^;]+") do
  local frames, keys = step:match("^(%d+) (.+)$")
  L.press(keys, tonumber(frames))
end

local played = false
L.on_exec(PLAYER_STORE, function()
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("frames %d", r.a1 % 0x100000000))
  if MOVIE and not played then r.a1 = COUNT end
end)
L.on_exec(NAME_CALL, function()
  local r = PCSX.getRegisters().GPR.n
  local at, s = r.a2 % 0x100000000, ""
  while b(at + #s) ~= 0 do s = s .. string.char(b(at + #s)) end
  if MOVIE and not played then
    played = true
    local name = string.format("MOV%02d\\%s", math.floor(tonumber(MOVIE:match("%d+")) / 10) * 10, MOVIE)
    for i = 1, #name do poke(at + i - 1, name:byte(i)) end
    poke(at + #name, 0)
  end
  L.log("movie " .. s .. (MOVIE and " -> " .. MOVIE or "") .. " frame " .. L.frame)
end)
