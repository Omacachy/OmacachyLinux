-- Handheld Game Mode session on Workspace 1 alongside Omarchy desktop.
hl.config({
  misc = { vrr = 2 },
  render = { direct_scanout = 1 },
})

-- GPD Win Mini Mouse-mode cursor and InputPlumber virtual pointer are slow at
-- default libinput sensitivity.
for _, name in ipairs({ "--mouse-for-windows-1", "inputplumber-mouse" }) do
  hl.device({
    name = name,
    sensitivity = 0.85,
    accel_profile = "flat",
  })
end

o.bind("SUPER + ALT + LEFT", "Previous workspace", hl.dsp.focus({ workspace = "r-1" }))
o.bind("SUPER + ALT + RIGHT", "Next workspace", hl.dsp.focus({ workspace = "r+1" }))

o.window({ class = "^gamescope$" }, {
  workspace = "1 silent",
  fullscreen = true,
  idle_inhibit = "fullscreen",
})

hl.on("hyprland.start", function()
  hl.exec_cmd(o.launch("omacachy-handheld-ws-guard"))
  hl.exec_cmd(o.launch("omacachy-handheld-gamemode"))
end)
