-- Shoot the password keyboard (op 0x86) while boxes.lua types BOARD on it, for tools/pictures.py: empty, half typed and
-- complete. Shots: f00NNNN.png. stills.lua opens the keyboard.
local opened
L.on_exec(0x80042f54, function() opened = opened or L.frame end)
L.on_frame(function(n)
  local t = opened and n - opened
  if t == 35 or t == 150 or t == 275 then L.shot(string.format("f%06d.png", n)) end
end)
