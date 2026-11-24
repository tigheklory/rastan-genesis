-- PROMT-ID-0181 bounded ORIGINAL ARCADE / GENESIS NTSC observer for the R2-S2
-- trap controller and R2-S3 boss record.  Reuses the established selector,
-- credit/start, and movement methods.  Production code/data are never changed.

local m = manager.machine
local cpu = assert(m.devices[":maincpu"])
local p = assert(cpu.spaces["program"])
local td = assert(os.getenv("TRACE_DIR"))
local mode = os.getenv("R2_REPAIR_MODE") or "crusher"
local platform = os.getenv("R2_REPAIR_PLATFORM") or "genesis"
local force_trap = os.getenv("R2_REPAIR_FORCE_TRAP") == "1"
local force_trap_phase = tonumber(os.getenv("R2_REPAIR_FORCE_TRAP_PHASE") or "1")
local maxf = tonumber(os.getenv("MAX_FRAMES") or "8000")
local out = assert(io.open(td .. "/events.tsv", "w"))
local A5 = platform == "arcade" and 0x0010c000 or 0x00ff0000
local region = platform == "arcade" and assert(m.memory.regions[":maincpu"]) or nil
local frame, appeared, closed = 0, nil, false
local last = {}
local taps = {}

local function r8(a) return p:read_u8(a) & 0xff end
local function r16(a) return p:read_u16(a) & 0xffff end
local function r32(a) return p:read_u32(a) & 0xffffffff end
local fields = {}
for _, port in pairs(m.ioport.ports) do
  for name, field in pairs(port.fields) do fields[name] = field end
end
local function key(name, on) if fields[name] then fields[name]:set_value(on and 1 or 0) end end
local function actor(off)
  return string.format("%03X:%02X,%02X,%02X,%02X,%02X,%02X,%02X,%08X,%04X,%04X,%04X,%02X,%02X,%02X,%02X,%02X",
    off, r8(A5+off), r8(A5+off+1), r8(A5+off+2), r8(A5+off+3),
    r8(A5+off+5), r8(A5+off+6), r8(A5+off+0x0d), r32(A5+off+0x0e),
    r16(A5+off+0x16), r16(A5+off+0x1a),
    r16(A5+off+0x1e), r8(A5+off+0x27), r8(A5+off+0x38),
    r8(A5+off+0x3a), r8(A5+off+0x3d), r8(A5+off+0x20))
end
local function row(event)
  out:write(string.format("%d\t%s\tpc=%06X\trec=%04X\tgroup=%04X\tphase288=%04X\tphase28A=%04X\tboss=%04X,%04X,%04X,%04X,%04X,%04X,%04X\tplayer=%04X,%04X,%04X\tmarkers=%02X,%02X,%02X,%02X,%02X\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n",
    frame, event, cpu.state["PC"].value & 0xffffff, r16(A5+0x13e), r16(A5+0x10cc),
    r16(A5+0x288), r16(A5+0x28a), r16(A5+0x13ac), r16(A5+0x13ae),
    r16(A5+0x13b0), r16(A5+0x13ba), r16(A5+0x272), r16(A5+0x2a2),
    r16(A5+0x2a6), r16(A5+0x10be), r16(A5+0x10c0),
    r16(A5+0x10e8), r8(A5+0x3930), r8(A5+0x3940), r8(A5+0x3950),
    r8(A5+0x3158), r8(A5+0x3578), actor(0x348), actor(0x388),
    actor(0x3c8), actor(0x408), actor(0x448), actor(0x488), actor(0x708)))
  out:flush()
end
local function observe(pc, name)
  taps[#taps+1] = p:install_read_tap(pc, pc+1, "r2repair_"..name,
    function(_, data) row(name); return data end)
end

if platform == "genesis" then
  -- Build-specific correlations are updated after the canonical address map is
  -- regenerated.  State sampling below does not depend on these observers.
  observe(0x04641a, "ARC_46216_R2_TRAP_CTL")
  observe(0x045534, "ARC_45330_BOSS_TRIGGER_CALLER")
  observe(0x0446a2, "ARC_4449E_BOSS_CREATE")
  observe(0x040dae, "ARC_40BAA_ACTOR_DISPATCH")
  observe(0x04ce2a, "ARC_4CC2C_BOSS_ROUND_DISPATCH")
  observe(0x04d30c, "ARC_4D110_R2_BOSS_UPDATE")
  observe(0x047348, "ARC_47140_GROUND_ENGINE")
  observe(0x0449f4, "ARC_447F0_ACTIVATE_DEATH")
  observe(0x046be2, "ARC_469E8_TRANSITION")
else
  observe(0x046216, "ARC_46216_R2_TRAP_CTL")
  observe(0x045330, "ARC_45330_BOSS_TRIGGER_CALLER")
  observe(0x04449e, "ARC_4449E_BOSS_CREATE")
  observe(0x040baa, "ARC_40BAA_ACTOR_DISPATCH")
  observe(0x04cc2c, "ARC_4CC2C_BOSS_ROUND_DISPATCH")
  observe(0x04d110, "ARC_4D110_R2_BOSS_UPDATE")
  observe(0x047140, "ARC_47140_GROUND_ENGINE")
  observe(0x0447f0, "ARC_447F0_ACTIVATE_DEATH")
  observe(0x0469e8, "ARC_469E8_TRANSITION")
end

out:write("frame\tevent\tstate\tactors(active,anim,face,mode,state,type,target,cell,x,y,base,pal,comp,hp,death,armed)\n")
local function finish(reason)
  if closed then return end
  closed = true; row("END_"..reason); out:close(); m:exit()
end

emu.register_frame_done(function()
  frame = frame + 1
  if platform == "arcade" then
    local selector = mode == "boss" and 0xf6 or 0xde
    region:write_u8(0x05ff9f, selector)
    pcall(function() p:write_u8(0x05ff9f, selector) end)
  end
  local coin_at, start_at = platform == "arcade" and 600 or 120, platform == "arcade" and 655 or 175
  key("Coin 1", frame >= coin_at and frame <= coin_at+12); key("P1 A", frame >= coin_at and frame <= coin_at+12)
  key("1 Player Start", frame >= start_at and frame <= start_at+12); key("P1 Start", frame >= start_at and frame <= start_at+12)
  if frame >= 200 then p:write_u16(A5+0x40, r16(A5+0x40) | 0x0040) end
  if not appeared and r16(A5)==2 and r16(A5+2)==3 then appeared=frame; row("GAMEPLAY") end
  if appeared then
    local t=frame-appeared
    if force_trap and mode == "crusher" and t >= 30 and t <= 31 then
      p:write_u16(A5+0x10cc, 11)
      p:write_u16(A5+0x28a, force_trap_phase)
      row("HOST_ARM_TRAP_CONTROLLER")
    end
    key("P1 Right", true)
    key("P1 B", (t%28)<7); key("P1 C", (t%72)<12)
    local sig=string.format("%04X/%04X/%04X/%02X/%02X/%02X/%02X/%02X/%02X/%02X/%02X/%02X",
      r16(A5+0x13e),r16(A5+0x288),r16(A5+0x28a),r8(A5+0x348),r8(A5+0x34d),
      r8(A5+0x388),r8(A5+0x38d),r8(A5+0x3c8),r8(A5+0x3cd),r8(A5+0x408),
      r8(A5+0x40d),r8(A5+0x70d))
    if sig~=last.sig then row("STATE"); last.sig=sig end
    if frame%60==0 then row("SAMPLE") end
  end
  if frame>=maxf then finish("TIMEOUT") end
end)

_G.r2_gameplay_repair_trace_stop = emu.add_machine_stop_notifier(function()
  if not closed then closed=true; row("MACHINE_STOP"); out:close() end
end)
