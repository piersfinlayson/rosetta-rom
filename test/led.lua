-- Print the time of each change of the 1541's drive light.
local drive
for tag, device in pairs(manager.machine.devices) do
  if tag:find("c1541") and device.shortname == "m6502" then drive = device end
end
local last
led_tap = drive.spaces["program"]:install_write_tap(0x1c00, 0x1c00, "led",
  function(_, data)
    local on = data & 8
    if on ~= last then
      last = on
      print(string.format("LED %d %.3f", on >> 3,
                          manager.machine.time:as_double()))
    end
  end)
