-- Which movie frames reach the screen: one line per frame shown, "show <movie frame> at <game frame>".
-- Load after tools/debug/movie.lua. A frame missing here that the original disc shows was dropped by the overlay.
local last = -1
L.on_exec(0x80039744, function()
  local r = PCSX.getRegisters().GPR.n
  local at = (r.gp + 0xCE8) % 0x200000
  local m = PCSX.getMemPtr()
  local n = m[at] + m[at + 1] * 256
  if n ~= last then
    last = n
    L.log(string.format("show %d at %d", n, L.frame))
  end
end)
