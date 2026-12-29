-- Load after warp.lua. Measure the actual font records passed to the printer.
local function b(a) return PCSX.getMemPtr()[a % 0x200000] end
local function h(a) return b(a)+256*b(a+1) end
local function w(a) return h(a)+65536*h(a+2) end
local function put(a,x) PCSX.getMemPtr()[a % 0x200000] = x end
local function reg() return PCSX.getRegisters().GPR.n end
local function log(fmt,...) L.log(string.format("%d "..fmt,L.frame,...)) end
local seen, title = {}, nil
local glyphs
if TRACE_TEXT then
  L.on_exec(0x80029400,function()
    if glyphs then glyphs=glyphs..string.char(reg().a2) end
  end)
end
L.on_exec(0x8002a4e4,function()
  local r = reg()
  if title and r.a0==(PROMPT or 0x80011e6c) then
    -- Preview the actual card title instead of the save completion prompt.
    r.a0=title
  end
  local a, t = 0x80072d78+40*r.a1, r.a0
  local s = ""
  for i=0,31 do
    local x = b(t+i)
    if x==0 then break end
    s = s .. (x>=32 and x<128 and string.char(x) or ".")
  end
  local name = string.format("print %x %x %s at %d,%d size %dx%d pitch %dx%d font %d",
      t,r.ra,s,h(a+24)+h(a+16),h(a+26)+h(a+18),h(a+28),h(a+30),h(a+8),h(a+10),r.a1)
  if not seen[name] then log("%s",name) seen[name]=true end
  if TRACE_TEXT and s:find(TRACE_TEXT,1,true) then glyphs="" end
end)
L.on_exec(0x80028a34,function()
  local t = reg().a1
  log("load %x %d codeEnd %x", t,w(t+4),w(t+12))
  -- Copy a real op (or adjacent ops) over the opening talk. Keep script header,
  -- indices, scene setup and the original handler, avoiding an entire playthrough.
  if OP and w(t+12)==ENDCODE then
    local i = 0
    for byte in OP:gmatch("..") do
      put(t+DEST+i,tonumber(byte,16))
      i = i+1
    end
    log("injected %s", OP)
  elseif COPY and w(t+12)==ENDCODE then
    for i=0,COUNT-1 do put(t+DEST+i,b(t+COPY+i)) end
    log("copied %x to %x",COPY,DEST)
    if BOARD then
      -- After the answer, wait at a real message rather than executing the
      -- middle of the conditional that the injected op just overwrote.
      put(t+DEST+COUNT,0x3b) put(t+DEST+COUNT+1,2)
      put(t+DEST+COUNT+2,30) put(t+DEST+COUNT+3,0)
    end
  end
end)
L.on_exec(0x800232d0,function() log("answer %d",reg().v0) end)
L.on_exec(0x80043314,function() log("compare %d",reg().v0) end)
L.on_exec(0x8003cd28,function() log("save regions %d %d %d",reg().s0,reg().s4,reg().s6) end)
if BOARD then
  -- Feed successive grid positions to the keyboard's own circle handler.
  -- All key lookup, input, deletion, comparison and script result code runs.
  local index, ready = 1, 0
  L.on_exec(0x80042f54,function()
    if ready==0 then ready=L.frame+40 end
    if L.frame < ready or not BOARD[index] then return end
    local r,cell=reg(),BOARD[index]
    put(r.gp+0xe22,cell%17)
    put(r.gp+0xe24,math.floor(cell/17))
    r.v0=0x20
    log("key %d",cell)
    ready=L.frame+30
    index=index+1
  end)
end
if MENU_ADDR then
  -- The number puzzle uses this same list routine as era selection.
  L.on_exec(0x800436e8,function()
    if reg().a2==(ERA_MENU or 0x80012998) then reg().a2=MENU_ADDR end
  end)
end
if PLACE then
  L.on_exec(0x80022840,function() if L.frame>3800 then reg().v0=PLACE end end)
end
if SHOW_TITLE then
  L.on_exec(0x8003a504,function()
    log("title %x",reg().s6)
    local hex=""
    for i=0,63 do
      local x=b(reg().s6+i)
      if x==0 then break end
      hex=hex..string.format("%02x",x)
    end
    log("card title %s",hex)
    title=0x8000f900
    for i=0,59 do put(title+i,b(reg().s6+i)) end
    put(title+60,0)
  end)
end
if CARD then
  -- {name index, era index, hours, minutes} for the card title builder: the longest values it can hold.
  L.on_exec(0x8003a324,function() reg().a2,reg().a3=CARD[1],CARD[2] end)
  L.on_exec(0x8003a430,function() reg().v1,reg().a2=CARD[3],CARD[4] end)
end
L.on_exec(0x80017e4c,function()
  if not seen.full then log("sprite pool exhausted") seen.full=true end
end)
L.on_exec(0x80029e1c,function()
  if glyphs then log("page %d %s", #glyphs, glyphs) glyphs="" end
end)
L.on_exec(0x80029048,function() log("glyph slots exhausted") end)  -- the original allocator (marker build)
L.on_exec(0x80021ad0,function()  -- tools/asm/font.asm: alloc_full; other code on the original disc
  local ram=PCSX.getMemPtr()
  if ram[0x21ad0]==0x08 and ram[0x21ad3]==0x03 then log("glyph slots exhausted") end  -- jr ra
end)
if ITEMS then L.on_exec(0x80041b94,function() put(0x801f0f30,255) put(0x801f0f31,255) end) end
if SECOND then
  local pressed=false
  L.on_frame(function(n)
    if not pressed and n>=SECOND then L.press("circle",6) pressed=true end
  end)
end
