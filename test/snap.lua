-- Take snapshots of the main screen and count restarts. SNAP_RESET is the
-- address SNAP_CPU reads first after a reset.

-- SNAP_POKE is an address and the value it holds at power-on. MAME runs this
-- script again after the reset and before the CPU starts.
local address, value = os.getenv("SNAP_POKE"):match("(%x+)=(%x+)")
if address then
  if not snap_restarted then
    snap_restarted = true
    manager.machine:soft_reset()
    return
  end
  manager.machine.devices[os.getenv("SNAP_CPU")].spaces["program"]:write_u8(
    tonumber(address, 16), tonumber(value, 16))
end

-- These span more than the tune's longest note so at least one beat falls among
-- them.
local shots = { 6.0, 6.2, 6.4, 6.6, 6.8, 7.0, 7.2, 7.4 }
local index = 1
local restarts = 0
local screen = manager.machine.screens[":screen"]
if not screen then
  for _, s in pairs(manager.machine.screens) do screen = screen or s end
end

snap_taps = {}
for name, space in pairs(manager.machine.devices[os.getenv("SNAP_CPU")].spaces) do
  if name == "program" or name == "opcodes" then
    local width = space.data_width // 8
    local first = tonumber(os.getenv("SNAP_RESET")) // width * width
    snap_taps[#snap_taps + 1] = space:install_read_tap(
      first, first + width - 1, "restarts", function()
        if manager.machine.time:as_double() > 0.4 then
          restarts = restarts + 1
        end
      end)
  end
end

snap_subscription = emu.add_machine_frame_notifier(function()
  if not shots[index] then
    print("RESTARTS " .. restarts)
    manager.machine:exit()
  elseif manager.machine.time:as_double() >= shots[index] then
    screen:snapshot(index .. ".png")
    index = index + 1
  end
end)
