-- Adapt the Build 0378 route sampler and Build 0169 collision read/write
-- taps to the selector-0 entry and first forward traversal.
local m = manager.machine
local cpu = assert(m.devices[":maincpu"])
local mem = assert(cpu.spaces["program"])
local arcade = os.getenv("TARGET_PLATFORM") == "arcade"
local base = arcade and 0x10c000 or 0xff0000
local ring = base + 0x1e00
local stage = tonumber(os.getenv("EXPECT_STAGE") or "46")
local limit = tonumber(os.getenv("MAX_FRAMES") or "1250")
local route = os.getenv("ROUTE") or "jump"
local scroll_lock = route == "scroll_lock"
local reversal_frontier = tonumber(os.getenv("REVERSAL_FRONTIER") or "")
local natural = os.getenv("VIA_R2_BOSS") == "1"
local jump_period = tonumber(os.getenv("JUMP_PERIOD") or "76")
local jump_delay = tonumber(os.getenv("JUMP_DELAY") or "0")
local fg_address = tonumber(os.getenv("STAGED_FG_ADDR") or "")
local assist = os.getenv("DAMAGE_ASSIST") == "1"
local first_group_captured = false
local outdir = assert(os.getenv("TRACE_DIR"))
local out = assert(io.open(outdir .. "/route.tsv", "w"))
local reads = assert(io.open(outdir .. "/probes.tsv", "w"))
local writers = assert(io.open(outdir .. "/writers.tsv", "w"))
local scroll = scroll_lock and assert(io.open(outdir .. "/scroll_lock.tsv", "w")) or nil
local fields, taps = {}, {}
for _, port in pairs(m.ioport.ports) do
    for name, field in pairs(port.fields) do fields[name] = field end
end
local function key(name, on)
    if fields[name] then fields[name]:set_value(on and 1 or 0) end
end
local function reg(name)
    local value = cpu.state[name]
    return value and value.value or 0
end
local function word(offset) return mem:read_u16(base + offset) end
local function save_words(name, address, count)
    local dump = assert(io.open(outdir .. "/" .. name .. ".bin", "wb"))
    local bytes = {}
    for i = 0, count-1 do bytes[#bytes+1] = string.pack(">I2", mem:read_u16(address + 2*i)) end
    dump:write(table.concat(bytes))
    dump:close()
end
local function save(name) save_words(name, ring, 4096) end
local frame, started, capturing = -1, nil, false
local hist, last = {}, {}
local function pc()
    local value = reg("CURPC")
    return (value ~= 0 and value or reg("PC")) & 0xffffff
end
local probe_lo = tonumber(os.getenv("PROBE_LO") or (arcade and "0x53900" or "0x53a00"))
local probe_hi = tonumber(os.getenv("PROBE_HI") or (arcade and "0x54080" or "0x54300"))
reads:write("frame\tpc\taddress\tword\trecord\tx\ty\tmode\tfgx\tfgy\tstrip\tgroup\n")
writers:write("frame\tpc\twrites\tfirst\tlast\trecord\tfill_remaining\tfirst_source_a1\tfirst_d6\n")
out:write("frame\trecord\tx\ty\tmode\tfgx\tfgy\tstrip\tgroup\tstage\tselector\n")
if scroll then
    assert(arcade and not assist and not natural, "scroll_lock uses original arcade input only after round selection")
    scroll:write("frame\trecord\tplayer_x\tplayer_y\tmode\ta_x\ta_y\tb_x\tthreshold\tlock\tflags\tstep\ta_fraction\tb_fraction\tb_descriptor\tb_column\tenergy\tinput\n")
end
local active = false
local function install_taps()
taps[1] = mem:install_write_tap(ring, ring + 0x1fff, "entry_collision_writes", function(addr, data, mask)
    if active or word(0x1242) == stage then
        local address = pc()
        local row = hist[address]
        if not row then
            row = {0, addr, addr, word(0x013e), word(0x10aa), reg("A1"), reg("D6")}
            hist[address] = row
        end
        row[1], row[3] = row[1] + 1, addr
    end
end)
taps[2] = mem:install_read_tap(ring, ring + 0x1fff, "player_collision_reads", function(addr, data, mask)
    if capturing then return end
    local address = pc()
    if address < probe_lo or address > probe_hi or not active then return end
    local rec, x, y, mode = word(0x013e), word(0x10be), word(0x10c0), word(0x10e8)
    local signature = string.format("%X:%X:%X:%X", address, addr, data & 0xffff, mode)
    if last[signature] == frame then return end
    last[signature] = frame
    reads:write(string.format("%d\t%06x\t%06x\t%04x\t%d\t%d\t%d\t%d\t%04x\t%04x\t%d\t%d\n",
      frame,address,addr,data & 0xffff,rec,x,y,mode,word(0x10ae),word(0x10b0),word(0x10ca),word(0x10cc)))
end)
end
local region = arcade and assert(m.memory.regions[":maincpu"]) or nil
local selector = tonumber(os.getenv("START_SELECTOR") or "0xfd")
emu.register_frame_done(function()
    frame = frame + 1
    if frame == 100 and not scroll_lock then install_taps() end
    if region and (not scroll_lock or not started) then
        region:write_u8(0x05ff9f, selector)
        mem:write_u8(0x05ff9f, selector)
    end
    local coin_at, start_at = arcade and 600 or 120, arcade and 655 or 175
    key("Coin 1", frame >= coin_at and frame <= coin_at+12)
    key("P1 A", frame >= coin_at and frame <= coin_at+12)
    key("1 Player Start", frame >= start_at and frame <= start_at+12)
    key("P1 Start", frame >= start_at and frame <= start_at+12)
    local rec, mode = word(0x013e), word(0x10e8)
    active = word(0x1242) == stage and rec >= stage + 1 and word(0) == 2 and word(2) == 3 and word(0x10be) ~= 0
    if active and not started then
        started = frame
        capturing = true
        if not scroll_lock then save("entry") end
        capturing = false
    end
    local t = started and frame - started or -1
    if assist and active then
        mem:write_u16(base + 0x40, word(0x40) | 0x40)
    end
    local boss = natural and word(0x1242) == 45 and word(0) == 2 and word(2) == 3
    local moving = t >= 35
    local jumping = moving and route == "jump" and t >= 35 + jump_delay
        and (t-35-jump_delay) % jump_period < 7
    local right = moving or (boss and frame % 320 < 180)
    local left = boss and not right
    if scroll_lock and active then
        local frontier = (rec - stage - 1)*64 + word(0x10cc)*4 + word(0x10ca)
        local threshold = word(0x10b8)
        if threshold >= 0x8000 then threshold = threshold - 0x10000 end
        if frontier >= (reversal_frontier or 398) then
            left, right = threshold >= 160, threshold < 160
            jumping = not reversal_frontier and right and frame % 35 < 7
        else
            jumping = moving and (t-35-jump_delay) % jump_period < 7
        end
        scroll:write(table.concat({
            frame, rec, word(0x10be), word(0x10c0), mode, word(0x10ae), word(0x10b0), word(0x10ec),
            threshold, word(0x020c), word(0x10d0), word(0x10d8), word(0x10b2), word(0x10f2),
            mem:read_u32(base + 0x10fc), word(0x10f6), word(0x013a),
            left and "left" or right and "right" or "neutral",
        }, "\t"), "\n")
    end
    key("P1 Right", right)
    key("P1 RIGHT", right)
    key("P1 Left", left)
    key("P1 LEFT", left)
    jumping = jumping or (boss and frame % 39 < 10)
    key("P1 Button 2", jumping)
    key("P1 C", jumping)
    local attack = (moving and (t-35) % 14 < 5) or (boss and frame % 16 < 8)
    -- Same HP-only assistance as the existing round-completion gate. Clear
    -- no boss flags and leave the retained round transition in charge.
    if boss then mem:write_u16(base + 0x013a, 0x1800) end
    key("P1 Button 1", attack)
    key("P1 B", attack)
    for address,row in pairs(hist) do
        writers:write(string.format("%d\t%06x\t%d\t%06x\t%06x\t%d\t%d\t%08x\t%08x\n",
          frame,address,row[1],row[2],row[3],row[4],row[5],row[6],row[7]))
    end
    hist = {}
    if active then
        out:write(string.format("%d\t%d\t%d\t%d\t%d\t%04x\t%04x\t%d\t%d\t%d\t%d\n",
          frame,rec,word(0x10be),word(0x10c0),mode,word(0x10ae),word(0x10b0),word(0x10ca),word(0x10cc),stage,word(0x10a8)))
        if not scroll_lock and (t == 35 or t == 190) then
            capturing = true
            save("offset_" .. t)
            capturing = false
        end
        if not scroll_lock and (t == 70 or t == 390) then
            pcall(function() m.screens:at(1):snapshot(outdir .. "/frame_" .. t .. ".png") end)
        end
        if fg_address and not first_group_captured and rec == stage+1 and word(0x10cc) == 1 then
            capturing = true
            save("first_group_collision")
            save_words("first_group_fg", fg_address, 2048)
            capturing = false
            first_group_captured = true
        end
    end
    if frame >= limit then
        if scroll then scroll:close() end
        out:close(); writers:close(); reads:close(); m:exit()
    end
end)
