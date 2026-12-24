-- Record which bytes of the ROM the CPU reads, as one digit per byte in
-- READS_OUT. READS_RANGES lists the addresses it is mapped at.
local cpu = manager.machine.devices[os.getenv("READS_CPU")]
local image = 0x2000
seen = seen or {}
taps = {}

local function tap(space, first, last)
  local width = space.data_width // 8
  taps[#taps + 1] = space:install_read_tap(first, last, "reads",
    function(address, _, mask)
      for lane = 0, width - 1 do
        local byte = space.endianness == "big" and width - 1 - lane or lane
        if (mask >> (byte * 8)) & 0xff ~= 0 then
          seen[(address + lane) % image] = true
        end
      end
    end)
end

for name, space in pairs(cpu.spaces) do
  if name == "program" or name == "opcodes" then
    for first, last in os.getenv("READS_RANGES"):gmatch("(%x+)-(%x+)") do
      tap(space, tonumber(first, 16), tonumber(last, 16))
    end
  end
end

reads_stop = emu.add_machine_stop_notifier(function()
  local out = {}
  for at = 0, image - 1 do out[at + 1] = seen[at] and "1" or "0" end
  local file = io.open(os.getenv("READS_OUT"), "w")
  file:write(table.concat(out))
  file:close()
end)

-- Some machines install their memory map at reset, which removes the taps.
-- MAME runs this script again after a reset, so they are added again.
if not reads_restarted then
  reads_restarted = true
  manager.machine:soft_reset()
end
