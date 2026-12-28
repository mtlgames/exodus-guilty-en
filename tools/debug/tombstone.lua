-- With warp.lua and SCENE='b205', start at the tombstone conversation.
-- The normal entry expects a movement ID from a caller the warp skipped.
local image
L.on_exec(0x80028A34, function()
  if VIEW_READY then image = PCSX.getRegisters().GPR.n.a1 % 0x200000 end
end)
L.on_exec(0x80024228, function()
  if not image then return end
  local ram = PCSX.getMemPtr()
  local pos = image + 2876  -- B205_0076, first operand at 2878
  assert(ram[pos] == 0x3B and ram[pos+2] == 76)
  local pc = PCSX.getRegisters().GPR.n.gp % 0x200000 + 0x1090
  for i = 0, 3 do ram[pc+i] = math.floor((0x80000000 + pos) / 256^i) % 256 end
  image = nil
  VIEW_READY = false
end)
