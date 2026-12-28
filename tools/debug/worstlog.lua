-- Fill the message log with given rows (tools/pictures.py, case "log": the most crowded ones of the script).
-- LOG_ROWS: a Lua file returning the rows. Load after warp.lua with SCENE='menu_log'.
local rows = dofile(ROOT .. LOG_ROWS)
local AREA = 0x8000FE00  -- unused low RAM, 512 bytes
local ROW_PRINTED = 0x8002B2EC  -- the log's own call of the printer returns here
local filled, printed = {}, 0

L.on_exec(0x8002A7F0, function()
  local r = PCSX.getRegisters().GPR.n
  if r.ra % 0x100000000 ~= ROW_PRINTED then return end
  local ram = PCSX.getMemPtr()
  if not filled[1] then
    local at = AREA
    for i, row in ipairs(rows) do
      filled[i] = at
      for k = 1, #row do ram[(at + k - 1) % 0x200000] = row:byte(k) end
      ram[(at + #row) % 0x200000] = 0
      at = at + #row + 1
    end
    if at > AREA + 0x200 then error("the rows do not fit the spare RAM") end
  end
  printed = printed + 1
  r.a0 = filled[(printed - 1) % #rows + 1]
  L.log("LOGROW " .. printed)
end)
