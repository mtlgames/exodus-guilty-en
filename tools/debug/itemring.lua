-- Walk the item ring (tools/pictures.py). Load BEFORE warp.lua with SCENE='menu_items', RING=<number of steps> and
-- OWNED={first,last}: the bytes of Ales's item bits to fill, 8 items each (0-1 his own, 2-4 Kasumi's and Sui's).
-- After the menu opens: one shot per item (item<nn>.png), then circle and one more shot.
L.on_exec(0x80041B94, function()
  for i = 0, 4 do PCSX.getMemPtr()[0x1F0F30 + i] = (i >= OWNED[1] and i <= OWNED[2]) and 255 or 0 end
end)
-- L.press is wrapped to know the frame at which the queued route ends.
local total, press = 0, L.press
function L.press(keys, frames)
  total = total + frames
  press(keys, frames)
end
local added, shots = false, {}
L.on_frame(function(n)
  -- the option screen's "Item" setting: 0 the translated names, 1 the disc's own English names
  if NAMES and n > 3000 then PCSX.getMemPtr()[0x92320] = NAMES end
  if not added then
    added = true
    press("-", 60)
    local at = total + 60
    for i = 1, RING do
      shots[at + 1] = string.format("item%02d.png", i)
      press("-", 4)
      press("right", 6)
      press("-", 40)
      at = at + 50
    end
    press("circle", 6)
    press("-", 100)
    shots[at + 90] = "itemuse.png"
  end
  if shots[n] then L.shot(shots[n]) end
end)
