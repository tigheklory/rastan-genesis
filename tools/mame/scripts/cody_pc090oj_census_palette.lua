-- Add effective PC090OJ palette evidence to the existing arcade actor harness.
local program = assert(manager.machine.devices[":maincpu"].spaces["program"])
local trace = assert(io.open(assert(os.getenv("CODY_CENSUS_PALETTE_OUT")), "w"))
local control = 0
local frame = 0
local tap = program:install_write_tap(0x380000, 0x380001, "Cody census sprite control",
    function(_, value, mask) control = (control & ~mask) | (value & mask) end)
trace:write("frame,control,step,writer_active,words\n")
emu.register_frame_done(function()
    frame = frame + 1
    if frame >= 200 and frame % 2 == 0 then
        local words = {}
        local start = 0x200000 + ((control & 0xe0) >> 1) * 32
        for i = 0, 255 do
            words[#words+1] = string.format("%04X", program:read_u16(start + 2*i))
        end
        trace:write(string.format("%d,%04X,%d,%d,%s\n", frame, control, program:read_u16(0x10c270),
            program:read_u16(0x10c26e), table.concat(words, "|")))
    end
end)
_G.cody_census_palette_stop = emu.add_machine_stop_notifier(function()
    tap:remove()
    trace:close()
end)
dofile(assert(os.getenv("CODY_CENSUS_ACTOR_HARNESS")))
