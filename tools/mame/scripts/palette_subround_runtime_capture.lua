-- Prompt 0014: Genesis-NTSC runtime proof for one direct-start subround.
-- Reuses the established coin/start cadence and terminal VDP-port read method.
local m=manager.machine
local p=assert(m.devices[":maincpu"].spaces["program"])
local screen=nil; for _,candidate in pairs(m.screens) do screen=candidate; break end
assert(screen)
local out=assert(os.getenv("TRACE_DIR"))
local expect=tonumber(assert(os.getenv("EXPECT_STAGE")))
local staged=tonumber(assert(os.getenv("STAGED_PALETTE_ADDR")))
local active_record=tonumber(assert(os.getenv("ACTIVE_RECORD_ADDR")))
local active_package=tonumber(assert(os.getenv("ACTIVE_PACKAGE_ADDR")))
-- Optional late capture for presentation faults that survive player appearance.
local capture_frame=tonumber(os.getenv("CAPTURE_FRAME") or "")
local scene_addr=tonumber(os.getenv("SCENE_ADDR") or "0xffc640")
local boundary_debug
if capture_frame then
  local boundary=tonumber(os.getenv("FILL_COMPLETE_ADDR") or "")
  local mode2=tonumber(os.getenv("VDP_SET_REG_ADDR") or "")
  if boundary or mode2 then
    boundary_debug=assert(m.debugger).consolelog
    local debug=m.devices[":maincpu"].debug
    if boundary then
      debug:bpset(boundary,"1",
        'printf "FILL stage=%04X cursor=%04X source=%08X\\n",w@ff1242,w@ff013e,d@ff1100; g')
    end
    if mode2 then
      debug:bpset(mode2,"(d0&ff)==1",
        'printf "MODE2 value=%02X caller=%06X\\n",d1&ff,d@sp; g')
    end
    m.debugger:command("go")
  end
end
-- A controlled section request exercises the original checkpoint lookup/fill.
-- The diagnostic changes the requested section only. The game selects the seed.
local section=tonumber(os.getenv("CHECKPOINT_SECTION") or "")
if section then
  local init=tonumber(assert(os.getenv("CHECKPOINT_INIT_ADDR")))
  local debug=m.devices[":maincpu"].debug
  debug:bpset(init,string.format("w@ff1242==%X",expect),
    string.format('printf "CHECKPOINT requested=%04X\\n"; do w@ff1242=%X; g',section,section))
  m.debugger:command("go")
end
-- Optional controlled stimulus for the retained mode-9 writer, sampled in
-- isolation from input reachability. The writer advances the clock itself.
local phase_target=tonumber(os.getenv("CAPTURE_WATER_VALUATION") or "")
local phase_address=phase_target and tonumber(assert(os.getenv("WATER_VALUATION_ADDR")))
local phase_frame, phase_armed
local restore_limit=tonumber(os.getenv("CAPTURE_RESTORES") or "")
local jump_period=tonumber(os.getenv("CAPTURE_JUMP_PERIOD") or "")
local capture_record=tonumber(os.getenv("CAPTURE_ACTIVE_RECORD") or "")
local restores, death_frame, lifecycle = 0, nil, nil
if restore_limit then
  lifecycle=assert(io.open(out.."/lifecycle.tsv","w"))
  lifecycle:write("frame\tevent\tstage\tcursor\tlives\tpackage\n")
end
local fields={}; for _,port in pairs(m.ioport.ports) do for n,f in pairs(port.fields) do fields[n]=f end end
local function key(n,on) if fields[n] then fields[n]:set_value(on and 1 or 0) end end
local function r16(a) return p:read_u16(a)&0xffff end
local function dump_words(path, words)
  local f=assert(io.open(path,"wb")); for _,w in ipairs(words) do
    f:write(string.char((w>>8)&255,w&255))
  end; f:close()
end
local function vdp_read_cmd(a,c)
  p:write_u16(0xc00004,(a&0x3fff)|((c&3)<<14))
  p:write_u16(0xc00004,((a>>14)&3)|((c&0x3c)<<2))
end
local function capture(frame,appeared)
  screen:snapshot(out.."/frame.png")
  local sw={}; for i=0,63 do sw[#sw+1]=r16(staged+i*2) end
  dump_words(out.."/staged_cram.bin",sw)
  if capture_frame then
    for _, name in ipairs({"A","B"}) do
      local base=assert(tonumber(os.getenv("STAGED_PLANE_"..name)))
      local words={}
      for i=0,2047 do words[#words+1]=r16(base+i*2) end
      dump_words(out.."/staged_plane_"..name..".bin",words)
    end
    local readiness=assert(tonumber(os.getenv("READINESS_ADDR")))
    local f=assert(io.open(out.."/display.tsv","w"))
    f:write(string.format("readiness=%d player_x=%04X\n",
      p:read_u8(readiness),r16(0xff10be)))
    f:close()
    if boundary_debug then
      local log=assert(io.open(out.."/fill_complete.tsv","w"))
      for i=1,#boundary_debug do
        local line=tostring(boundary_debug[i])
        if line:match("^FILL ") or line:match("^MODE2 ") then log:write(line,"\n") end
      end
      log:close()
    end
  end
  vdp_read_cmd(0,8); local cw={}; for _=0,63 do cw[#cw+1]=r16(0xc00000) end
  dump_words(out.."/actual_cram.bin",cw)
  p:write_u16(0xc00004,0x8f02); vdp_read_cmd(0,0)
  local vf=assert(io.open(out.."/actual_vram.bin","wb")); for _=0,0x7fff do
    local w=r16(0xc00000); vf:write(string.char((w>>8)&255,w&255))
  end; vf:close()
  local meta=assert(io.open(out.."/runtime.tsv","w"))
  meta:write("frame\tappeared\texpect_stage\tstage\trecord_cursor\tactive_record\tactive_package\tscene\tplayer_state\n")
  meta:write(string.format("%d\t%d\t%04X\t%04X\t%04X\t%04X\t%04X\t%02X\t%04X\n",
    frame,appeared,expect,r16(0xff1242),r16(0xff013e),r16(active_record),
    r16(active_package),p:read_u8(scene_addr)&255,r16(0xff10e8)))
  meta:close(); m:exit()
end
local frame,appeared=0,nil
emu.register_frame_done(function()
  frame=frame+1
  key("Coin 1",frame>=120 and frame<=132); key("P1 A",frame>=120 and frame<=132)
  key("1 Player Start",frame>=175 and frame<=187); key("P1 Start",frame>=175 and frame<=187)
  if not appeared and r16(0xff0000)==2 and r16(0xff0002)==3 then appeared=frame end
  if appeared then
    key("P1 Right",true)
    if jump_period then key("P1 C", (frame-appeared)%jump_period<7) end
  end
  if restore_limit then
    local active=r16(0xff0000)==2 and r16(0xff0002)==3
    local mode=r16(0xff10e8)
    local control=active and mode>=1 and mode<=3
    local function log(event)
      lifecycle:write(string.format("%d\t%s\t%d\t%d\t%d\t%d\n",frame,event,
        r16(0xff1242),r16(0xff013e),r16(0xff0100),r16(active_package)))
      lifecycle:flush()
    end
    if appeared and mode==8 and not death_frame then
      death_frame=frame
      log("death")
    elseif death_frame and control then
      death_frame=nil
      restores=restores+1
      log("control_restored")
      if restores>=restore_limit then capture(frame,appeared) end
    end
    if control and os.getenv("RESTORE_TEST_LOW_HP")=="1" and r16(0xff013a)>1 then
      -- Leave collision and the death/respawn transitions in arcade code.
      p:write_u16(0xff013a,1)
    end
    if frame>=3200 then capture(frame,appeared or -1) end
  elseif phase_target then
    if appeared and not phase_armed and r16(active_record)>=51 and r16(active_record)<53 then
      phase_armed=true
      p:write_u16(0xff12ea,0)
      p:write_u16(0xff12ee,9)
    end
    if phase_armed and p:read_u8(phase_address)==phase_target then
      phase_frame=phase_frame or frame
      if frame>=phase_frame+2 then capture(frame,appeared) end
    end
    if frame>=1600 then capture(frame,appeared or -1) end
  elseif capture_record then
    if appeared and r16(active_record)==capture_record then
      phase_frame=phase_frame or frame
      if frame==phase_frame+2 then capture(frame,appeared) end
    end
    if frame>=2800 then capture(frame,appeared or -1) end
  elseif capture_frame and frame>=capture_frame then capture(frame,appeared or -1)
  elseif not capture_frame and appeared and frame>=appeared+120 then capture(frame,appeared)
  elseif frame>=1600 then capture(frame,appeared or -1) end
end)
