-- Log every BIOS kanji-font lookup (Krom2RawAdd wrapper at 0x8004ED6C): code and caller. Run with --debugger.
local count, seen = 0, {}
L.on_exec(0x8004ED6C, function()
  local r = PCSX.getRegisters()
  local code = r.GPR.n.a0 % 0x10000
  if not seen[code] and count < 400 then
    seen[code], count = true, count + 1
    L.log(string.format("krom code=%04x ra=%08x", code, r.GPR.n.ra))
  end
end)
