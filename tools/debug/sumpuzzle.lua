-- Work the number puzzle of B469 (op 0x92) after stills.lua opened it, for tools/pictures.py: cross with no piece in
-- hand opens "Give up / Try again", START opens "Confirm / Cancel". Shots: f00NNNN.png every 90 frames.
local KEYS = {[5500] = "cross", [5590] = "down", [5680] = "circle", [5860] = "right", [5950] = "circle",
              [6040] = "start", [6130] = "circle"}
L.on_frame(function(n)
  if KEYS[n] then L.press(KEYS[n], 6) end
  if n >= 5580 and n <= 6750 and n % 90 == 0 then L.shot(string.format("f%06d.png", n)) end
end)
